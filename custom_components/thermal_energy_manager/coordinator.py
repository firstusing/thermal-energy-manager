"""Coordinator for simulation and conditionally authorized normal solar live control."""
from datetime import timedelta
import logging
import asyncio
from time import monotonic

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, TEMPERATURE_ROLES, BINARY_ROLES, ACTOR_ROLES, POWER_ROLES, DEFAULTS, ROLE_LABELS, HEAT_PUMP_ROLES, LIVE_CHANNELS, resolved_config, DEMAND_ROLES, TARGET_ROLES, NORMAL_LIVE_ACTORS, TRANSFER_PUMPS
from .core import Differential, StorageRelease, estimated_energy, finite_number
from .journal import Journal
from .grid import grid_power
from .live import SolarLive, CirculationLive, SOLAR_ROLES
from .transfer import TransferPair, MAX_ATTEMPTS
from .wood import WoodPump, WARN_ATTEMPTS
from .strategy import PlantStrategy, aggregate_demand, LABELS
from .readings import normalize_reading, AGE_UNCONFIRMED

_LOGGER = logging.getLogger(__name__)


class ThermalCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, _LOGGER, name="Thermal Energy Manager", update_interval=timedelta(seconds=10), config_entry=entry)
        self.entry = entry
        self.config = resolved_config(entry.options or entry.data)
        self.started = monotonic()
        self.solar = {"house": Differential(), "garage": Differential()}
        self.release = StorageRelease()
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.journal", private=True)
        self.journal = Journal()
        self.journal_error = None
        self.live = {c: SolarLive(c) for c in LIVE_CHANNELS}
        self.normal_live = {a:CirculationLive(a) for a in NORMAL_LIVE_ACTORS if a not in TRANSFER_PUMPS}
        self.transfer = TransferPair()
        self.wood = WoodPump()
        self.strategy = PlantStrategy()
        self.stopping = False

    async def async_load_journal(self):
        try:
            stored = await self.store.async_load()
            self.journal = Journal(stored.get("events", []) if isinstance(stored, dict) else [])
        except Exception:
            self.journal_error = "Protokoll konnte nicht geladen werden; bisherige Datei wird nicht überschrieben."
            _LOGGER.exception("TEM-Protokoll konnte nicht geladen werden")

    def _journal_data(self):
        return {"events": list(self.journal.events)}

    async def async_flush_journal(self):
        if self.journal_error:
            return
        try:
            await self.store.async_save(self._journal_data())
        except Exception:
            _LOGGER.exception("TEM-Protokoll konnte nicht gespeichert werden")

    def read(self, key, kind, utc):
        entity = self.config.get(key)
        detail = {"entity": entity, "raw": None, "unit": None, "reported_at": None, "age_s": None}
        if key in HEAT_PUMP_ROLES and not self.config["heat_pump_enabled"]:
            detail["entity"] = None
            return None, "Wärmepumpen-Monitoring deaktiviert", detail
        meter_mode = self.config["grid_meter_mode"]
        if (key == "grid_signed" and meter_mode != "signed") or (key in ("grid_import", "grid_export") and meter_mode != "separate"):
            detail["entity"] = None
            detail["inactive"] = True
            return None, "Messquelle in gewähltem Netzmodus nicht aktiv", detail
        if not entity:
            return None, "Nicht konfiguriert", detail
        state = self.hass.states.get(entity)
        if state is None:
            return None, "Entität nicht gefunden", detail
        reported = getattr(state, "last_reported", None) or state.last_updated
        age = max(0, (utc - reported).total_seconds())
        detail.update(raw=state.state, unit=state.attributes.get("unit_of_measurement"),
                      reported_at=reported.isoformat(), age_s=round(age))
        max_age = self.config["power_stale_s" if kind in ("power", "signed_power") else "stale_s"]
        value, reason = normalize_reading(state.state, detail["unit"], kind, 0 if key in TARGET_ROLES else age, max_age, key.startswith("collector"))
        return value, reason, detail

    def _live_allowed(self):
        # Recheck persisted mode before each action; an options change stops the old coordinator.
        return (not self.stopping and self.config["operation_mode"] == "live"
                and resolved_config(self.entry.options or self.entry.data) == self.config)

    def _room_demand(self, i, values, readings, utc):
        k=f"heating_demand_{i}"
        max_age=self.config["live_stale_s"]
        if self.config.get(k):
            age=readings[k]["age_s"]
            return values[k], bool(values[k] is not None and age is not None and age<=max_age)
        entities=self.config.get(f"climates_{i}") or []
        if not isinstance(entities,list):
            return None,False
        demands=[]
        all_fresh=bool(entities)
        for entity in entities:
            if not isinstance(entity,str) or not entity.startswith("climate."):
                demands.append(None);all_fresh=False;continue
            state=self.hass.states.get(entity)
            if not state or state.state in ("unknown","unavailable"):
                demands.append(None);all_fresh=False;continue
            action=state.attributes.get("hvac_action")
            demand=True if action=="heating" else False if action in ("idle","off","cooling","fan","dry") or state.state=="off" else None
            demands.append(demand)
            reported=getattr(state,"last_reported",None) or state.last_updated
            all_fresh=all_fresh and demand is not None and (utc-reported).total_seconds()<=max_age
        return aggregate_demand(demands),all_fresh

    async def _run_live(self, values, readings, initializing, utc, strategy, room_fresh):
        statuses = {}
        for c, controller in {**self.live, **self.normal_live}.items():
            solar=c in LIVE_CHANNELS
            actor = f"{c}_solar_pump" if solar else c
            p = f"live_{c}_"
            permit, _, permit_detail = self.read(p+"permit", "binary", utc)
            if not self._live_allowed():
                controller.suspend()
                status, target = "Simulation – keine Schaltung", None
            elif self.journal_error or not self.last_update_success:
                controller.fail("Gesperrt: Protokoll oder vorherige Datenaktualisierung fehlgeschlagen")
                status, target = controller.fault, None
            elif solar:
                status, target = controller.plan(self.config, monotonic(), initializing, values, readings, permit, permit_detail["age_s"])
            else:
                status, target = controller.plan(self.config,monotonic(),initializing,values,readings,permit,permit_detail["age_s"],
                                                strategy["decisions"].get(c,{}),room_fresh)
            entity = self.config.get(actor)
            if type(target) is bool and self._live_allowed() and isinstance(entity, str) and entity.startswith("switch."):
                service = "turn_on" if target else "turn_off"
                current = self.hass.states.get(entity)
                local = self.hass.states.get(self.config[p+"permit"])
                elapsed=max(0,(dt_util.utcnow()-utc).total_seconds())
                required=SOLAR_ROLES[c] if solar else ("cellar_upper","cellar_lower")
                fresh=permit_detail["age_s"] is not None and permit_detail["age_s"]+elapsed<=self.config["live_stale_s"] and all(
                    readings[k]["age_s"] is not None and readings[k]["age_s"]+elapsed<=self.config["live_stale_s"] for k in required)
                if not current or current.state != ("on" if values[actor] else "off") or not local or local.state != "on" or not fresh:
                    controller.suspend()
                    status = "Gesperrt: Aktor/Freigabe/Quelle seit Berechnung nicht bestätigt"
                else:
                    try:
                        await asyncio.wait_for(self.hass.services.async_call(
                            "switch", service, {"entity_id": entity}, blocking=True), timeout=5)
                        controller.sent(target, monotonic())
                        status = "Schaltbefehl gesendet – warte auf HA-Schaltmeldung"
                    except Exception:
                        controller.fail("Gesperrt: Schaltbefehl fehlgeschlagen")
                        status = controller.fault
                        _LOGGER.exception("TEM Live-Schaltung fehlgeschlagen: %s", c)
                    if self.journal.observe(f"live:command:{c}", (monotonic(), service),
                            f"Live {ROLE_LABELS[actor]}: {service}", f"{entity}: {status}", utc,
                            "warning" if controller.fault else "info") and not self.journal_error:
                        self.store.async_delay_save(self._journal_data, 10)
            statuses[c] = {"status": status, "entity": entity, "enabled": self.config.get(p+"enabled", False),
                           "last_command": controller.last_command, "permit": permit, "permit_age_s": permit_detail["age_s"],
                           "fault": controller.fault is not None, "label":ROLE_LABELS[actor]}
        return {"mode": "live" if self._live_allowed() else "read_only", "modules": statuses}

    async def _run_wood(self, values, wood, utc):
        """Runs before the other modules so that their waits or faults cannot delay it."""
        desired, _, detail, remaining = wood
        pump = values["wood_pump"]
        if not self._live_allowed():
            self.wood.clear_pending()
            status, target = "Simulation – keine Schaltung", None
        else:
            status, target = self.wood.plan(self.config, monotonic(), desired, pump, detail)
        entity = self.config.get("wood_pump")
        if type(target) is bool:
            service = "turn_on" if target else "turn_off"
            current = self.hass.states.get(entity)
            contact = self.hass.states.get(self.config["wood_active"])
            if (not current or current.state != ("on" if pump else "off")
                    or not contact or contact.state != ("on" if target else "off")):
                status = "Zustand seit Berechnung geändert – neue Prüfung im nächsten Zyklus"
            else:
                self.wood.sent(target, monotonic())
                try:
                    await asyncio.wait_for(self.hass.services.async_call(
                        "switch", service, {"entity_id": entity}, blocking=True), timeout=5)
                    status = "Schaltbefehl gesendet – warte auf HA-Schaltmeldung"
                except Exception:
                    status = "Schaltbefehl fehlgeschlagen – wird wiederholt"
                    _LOGGER.exception("TEM Live-Schaltung fehlgeschlagen: wood_pump")
                if self.wood.attempts <= WARN_ATTEMPTS and self.journal.observe("live:command:wood_pump", (monotonic(), service),
                        f"Live {ROLE_LABELS['wood_pump']}: {service}", f"{entity}: {status}", utc,
                        "warning" if self.wood.fault or "fehlgeschlagen" in status else "info") and not self.journal_error:
                    self.store.async_delay_save(self._journal_data, 10)
        if self.wood.fault:
            status = self.wood.fault
        return {"status": status, "entity": entity, "enabled": self.config["live_wood_pump_enabled"],
                "last_command": self.wood.last_command, "permit": None, "permit_age_s": None, "remaining_s": remaining,
                "fault": self.wood.fault is not None, "label": ROLE_LABELS["wood_pump"]}

    async def _run_transfer(self, values, readings, initializing, utc, strategy, room_fresh):
        """One service call for both pumps; also follows a pump that was switched from outside."""
        pair = self.transfer
        permits = {}
        for a in TRANSFER_PUMPS:
            permit, _, detail = self.read(f"live_{a}_permit", "binary", utc)
            permits[a] = (permit, detail["age_s"])
        if not self._live_allowed():
            pair.suspend()
            status, target = "Simulation – keine Schaltung", None
        else:
            status, target = pair.plan(self.config, monotonic(), initializing, values, readings, permits,
                                       strategy["decisions"], room_fresh, bool(self.journal_error or not self.last_update_success))
        entities = [self.config.get(a) for a in TRANSFER_PUMPS]
        if type(target) is bool:
            service = "turn_on" if target else "turn_off"
            def raw(entity):
                state = self.hass.states.get(entity)
                return state.state if state else None
            changed = any(type(values[a]) is bool and raw(e) != ("on" if values[a] else "off") for a, e in zip(TRANSFER_PUMPS, entities))
            denied = not pair.coupling and any(raw(self.config[f"live_{a}_permit"]) != "on" for a in TRANSFER_PUMPS)
            if changed or denied:
                status = "Zustand oder Freigabe seit Berechnung geändert – neue Prüfung im nächsten Zyklus"
            else:
                pair.sent(target, monotonic())
                result = "Schaltbefehl an beide Pumpen gesendet – warte auf HA-Schaltmeldung"
                try:
                    await asyncio.wait_for(self.hass.services.async_call(
                        "switch", service, {"entity_id": entities}, blocking=True), timeout=5)
                except Exception:
                    result = "Schaltbefehl fehlgeschlagen – wird wiederholt"
                    _LOGGER.exception("TEM Live-Schaltung fehlgeschlagen: Transferpumpen")
                if pair.attempts <= MAX_ATTEMPTS and self.journal.observe("live:command:transfer", (monotonic(), service),
                        f"Live Transferpumpen (Paar): {service}", f"{', '.join(entities)}: {status}. {result}", utc,
                        "warning" if pair.fault or "fehlgeschlagen" in result else "info") and not self.journal_error:
                    self.store.async_delay_save(self._journal_data, 10)
                status = result
        if pair.fault:
            status = pair.fault
        return {a: {"status": status, "entity": e, "enabled": self.config.get(f"live_{a}_enabled", False),
                    "last_command": pair.last_command, "permit": permits[a][0], "permit_age_s": permits[a][1],
                    "fault": pair.fault is not None, "label": ROLE_LABELS[a]} for a, e in zip(TRANSFER_PUMPS, entities)}

    def _log(self, data, utc):
        changed = self.journal.prune(utc)
        def observe(key, fp, title, detail, level="info"):
            nonlocal changed
            changed |= self.journal.observe(key, fp, title, detail, utc, level)
        live = data["live"]
        mode = "Initialisierung" if data["initializing"] else "Live" if live["mode"] == "live" else "Simulation"
        observe("mode", (data["initializing"], live["mode"]), "Betriebsmodus", mode)
        for channel, result in live["modules"].items():
            observe(f"live:status:{channel}", result["status"], f"Live {result.get('label',channel)}", result["status"],
                    "warning" if result["fault"] else "info")
        observe("grid:status", (data["grid"]["mode"], data["grid"]["positive_direction"], data["grid"]["status"]),
                "Netzleistungsmessung", data["grid"]["status"])
        for key in ("solar_house", "solar_garage", "garage_release"):
            status = data["decisions"][key]
            # Do not log every changing numerical value or countdown.
            label = {"solar_house": "Solar Haus", "solar_garage": "Solar Garage",
                     "garage_release": "Garagebeladung"}[key]
            observe(key, (status["state"], status["reason"], status.get("age_unconfirmed")), f"{label} – Modellentscheidung",
                    status["detail"], "info")
        for key,status in data["strategy"]["decisions"].items():
            observe(f"strategy:{key}", (status["state"],status["reason"],status["detail"]),
                    f"{LABELS[key]} – Modell", status["detail"])
        for role, quality in data["quality"].items():
            if not data["readings"][role]["entity"]:
                continue
            bad = role in data["invalid"] or role in data["age_warnings"]
            observe(f"quality:{role}", quality, f"Messwert: {ROLE_LABELS[role]}",
                    quality, "warning" if bad else "info")
        for role in (*ACTOR_ROLES, *BINARY_ROLES):
            if data["readings"][role]["entity"]:
                value = data["values"][role]
                observe(f"switch:{role}", value, switch_label(role),
                        "HA meldet EIN" if value is True else "HA meldet AUS" if value is False else "Schaltmeldung unbekannt")
        for role in ("cellar_upper", "cellar_lower", "garage_upper", "garage_middle", "garage_lower", "wood_pump_unconfirmed"):
            warning = role in data["warnings"]
            if warning or f"warning:{role}" in self.journal.previous:
                label = ROLE_LABELS.get(role, "Feststoffpumpe")
                unknown = (data["values"]["wood_active"] is None if role == "wood_pump_unconfirmed"
                           else data["values"][role] is None or role in data["age_warnings"])
                if warning:
                    status, detail, level = "active", ("Warnschwelle erreicht" if role != "wood_pump_unconfirmed"
                        else "Feststoffsignal aktiv, Pumpenschaltmeldung nicht bestätigt"), "warning"
                    title = "Hinweis"
                elif unknown:
                    status, detail, level = "unknown", "Vorheriger Hinweis kann wegen fehlender Messung nicht beurteilt werden.", "warning"
                    title = "Status unklar"
                else:
                    status, detail, level = "clear", "Vorheriger Modellhinweis ist bei gültigem Signal nicht mehr aktiv; keine Sicherheitsfreigabe.", "info"
                    title = "Modellhinweis beendet"
                observe(f"warning:{role}", status, f"{label}: {title}", detail, level)
        if changed and not self.journal_error:
            self.store.async_delay_save(self._journal_data, 10)

    async def _async_update_data(self):
        cfg = self.config
        now = monotonic()
        utc = dt_util.utcnow()
        values, quality, readings = {}, {}, {}
        for roles, kind in (((*TEMPERATURE_ROLES, *TARGET_ROLES), "temperature"), ((*BINARY_ROLES, *DEMAND_ROLES), "binary"),
                            (ACTOR_ROLES, "switch"), (POWER_ROLES, "power")):
            for role in roles:
                values[role], quality[role], readings[role] = self.read(role, "signed_power" if role == "grid_signed" else kind, utc)
        # A long unchanged HA report is not proof of dropout or of live telemetry.
        age_warnings = [key for key, reason in quality.items() if reason == AGE_UNCONFIRMED]
        model_values = dict(values)
        if cfg["temperature_strict_age"]:
            for key in age_warnings:
                model_values[key] = None
        initializing = now-self.started < cfg["startup_s"]
        demands, deltas, decisions = {}, {}, {}
        for channel, destination in (("house", "cellar_lower"), ("garage", "garage_lower")):
            roof = model_values[f"collector_{channel}"]
            store = model_values[destination]
            delta = roof-store if roof is not None and store is not None else None
            deltas[channel] = round(delta, 1) if delta is not None else None
            model = self.solar[channel]
            prefix = f"solar_{channel}"
            on, off, start, stop = (cfg[prefix+s] for s in ("_on","_off","_start_s","_stop_s"))
            storage_roles=("cellar_upper","cellar_lower") if channel=="house" else ("garage_upper","garage_middle","garage_lower")
            zone_values=[model_values[k] for k in storage_roles]
            capped=any(v is not None and v>=cfg[f"solar_{channel}_normal_max"] for v in zone_values)
            model_delta=min(delta,off) if capped and delta is not None else delta
            value = model.update(None if initializing else model_delta, now, on, off, start, stop)
            demands[channel] = value
            remaining = None
            if initializing:
                reason, detail = "initializing", "Initialisierung läuft; keine Modellfreigabe."
            elif delta is None:
                reason, detail = "missing", "Kollektor- oder Speichertemperatur fehlt oder ist ungültig."
            elif model.pending_since is not None:
                remaining = max(0, round((stop if model.active else start) - (now-model.pending_since)))
                reason = "stop_timer" if model.active else "start_timer"
                detail = "Ausschaltverzögerung läuft." if model.active else "Einschaltverzögerung läuft."
            elif value:
                reason, detail = "demand", "Solar-Differenzmodell fordert Wärmeübertragung an."
            else:
                reason, detail = "no_demand", "Keine normale Solar-Modellanforderung."
            if capped and not initializing:
                detail += " Normale Ladezielgrenze erreicht (kein Sicherheitslimit)."
            older = any(k in age_warnings for k in (f"collector_{channel}", *storage_roles))
            if older:
                detail += (" Strikte Altersprüfung: kein Modellwert." if cfg["temperature_strict_age"]
                           else " Ältere HA-Temperaturmeldung; nur unverifizierte Simulation.")
            decisions[f"solar_{channel}"] = {"state": value, "reason":reason, "detail":detail, "remaining_s":remaining, "age_unconfirmed":older}
        renewable = values["wood_active"]
        if values["house_solar_pump"] is True and demands["house"] is True:
            renewable = True
        upper, lower = model_values["cellar_upper"], model_values["cellar_lower"]
        release = self.release.update(upper, lower, None if initializing else renewable, now,
                                      cfg["load_min"], cfg["load_pause"], cfg["load_delay_s"])
        remaining = None
        if initializing:
            reason, detail = "initializing", "Initialisierung läuft."
        elif upper is None or lower is None or renewable is None:
            reason, detail = "missing", "Kellertemperaturen oder Signal der Wärmequelle fehlen."
        elif not renewable:
            reason, detail = "no_renewable", "Kein erfasstes erneuerbares Wärmesignal."
        elif release:
            reason, detail = "temperature_release", "Temperatur-/Zeitbedingung erfüllt; kein Nachweis der sicheren oder wirksamen Beladung."
        elif self.release.since is not None:
            remaining = max(0, round(cfg["load_delay_s"]-(now-self.release.since)))
            reason, detail = "load_timer", "Beide Kellertemperaturen erfüllen die Mindesttemperatur; Wartezeit läuft."
        else:
            reason, detail = "too_cold", "Beide Kellerzonen müssen die Mindesttemperatur durchgehend erreichen."
        older = any(k in age_warnings for k in ("cellar_upper", "cellar_lower")) or (
            values["wood_active"] is not True and values["house_solar_pump"] is True
            and decisions["solar_house"]["age_unconfirmed"])
        if older:
            detail += (" Strikte Altersprüfung für ältere Temperaturwerte aktiv." if cfg["temperature_strict_age"]
                       else " Ältere HA-Meldung; die Zeitbedingung ist keine bestätigte durchgehende Messung.")
        decisions["garage_release"] = {"state":release,"reason":reason,"detail":detail,"remaining_s":remaining,"age_unconfirmed":older}
        warning = []
        for role in ("cellar_upper", "cellar_lower", "garage_upper", "garage_middle", "garage_lower"):
            value = values[role]
            if value is not None and value >= cfg["cellar_warning" if role.startswith("cellar") else "garage_warning"]:
                warning.append(role)
        invalid = [key for key in quality if readings[key]["entity"] and values[key] is None]
        wood = self.wood.evaluate(cfg, now, values["wood_active"], values["wood_pump"])
        wood_live = cfg["live_wood_pump_enabled"] and cfg["live_wood_pump_confirmed"] and self._live_allowed()
        if values["wood_active"] is True and values["wood_pump"] is not True and not (wood_live and wood[1] == "start_delay"):
            warning.append("wood_pump_unconfirmed")
        energy = estimated_energy([model_values[k] for k in ("garage_upper", "garage_middle", "garage_lower")],
                                  cfg["garage_volume"], cfg["energy_reference"])
        grid = grid_power(cfg["grid_meter_mode"], cfg["grid_positive_direction"], values["grid_import"],
                          values["grid_export"], values["grid_signed"])
        # Guard legacy/malformed options even if configured outside the flow.
        if cfg["grid_meter_mode"] == "separate" and cfg.get("grid_import") and cfg.get("grid_import") == cfg.get("grid_export"):
            grid = grid_power("separate", cfg["grid_positive_direction"], None, None, None)
            grid["status"] = "Doppelte Netzsensor-Zuordnung; Berechnung blockiert"
        surplus = grid["surplus_w"]
        rooms=[self._room_demand(i,values,readings,utc) for i in range(1,4)]
        room_fresh={i:r[1] for i,r in enumerate(rooms,1)}
        local=dt_util.as_local(utc) if hasattr(dt_util,"as_local") else utc
        strategy=self.strategy.evaluate(cfg,now,local.hour,model_values,age_warnings,release,grid,[r[0] for r in rooms],initializing)
        for i, fresh in room_fresh.items():
            if not fresh and rooms[i-1][0] is not None:
                strategy["decisions"][f"heating_pump_{i}"]["age_unconfirmed"]=True
        if not all(room_fresh.values()):
            for k in ("garage_load_pump","garage_unload_pump","oil_enable","heat_pump_enable"):
                strategy["decisions"][k]["age_unconfirmed"]=True
        strategy["decisions"]["wood_pump"].update(state=wood[0], reason=wood[1], detail=wood[2], remaining_s=wood[3])
        wood_status = await self._run_wood(values, wood, utc)
        transfer_status = await self._run_transfer(values, readings, initializing, utc, strategy, room_fresh)
        live = await self._run_live(values, readings, initializing, utc, strategy, room_fresh)
        live["modules"].update(transfer_status)
        live["modules"]["wood_pump"] = wood_status
        hp = {"enabled": cfg["heat_pump_enabled"], "running": values["heat_pump_running"],
              "enable": values["heat_pump_enable"], "electric_w": values["heat_pump_electric"],
              "thermal_w": values["heat_pump_thermal"], "inlet_c": values["heat_pump_inlet"],
              "outlet_c": values["heat_pump_outlet"], "nominal_electric_w": cfg["heat_pump_nominal_electric"],
              "nominal_thermal_w": cfg["heat_pump_nominal_thermal"]}
        cop = (finite_number(hp["thermal_w"] / hp["electric_w"])
                     if hp["running"] is True and hp["thermal_w"] is not None
                     and hp["electric_w"] is not None and hp["electric_w"] > 0 else None)
        hp["cop"] = round(cop, 2) if cop is not None else None
        data = {
            "values": values, "quality": quality, "readings": readings, "initializing": initializing,
            "solar_house_delta": deltas["house"], "solar_garage_delta": deltas["garage"],
            "solar_house_demand": demands["house"], "solar_garage_demand": demands["garage"],
            "garage_release": release, "garage_energy": energy, "grid_surplus": surplus, "decisions": decisions,
            "grid": grid, "grid_import_power": grid["import_w"], "grid_export_power": grid["export_w"],
            "grid_net_power": grid["net_w"], "live": live, "strategy": strategy,
            "warnings": warning, "invalid": invalid, "age_warnings": age_warnings,
            "heat_pump": hp, "updated_at": utc.isoformat(),
        }
        self._log(data, utc)
        return data


def switch_label(role):
    return f"{ROLE_LABELS.get(role, role)} – Zustandsmeldung"
