"""Normal circulation requests only, subordinate to independent local protection."""
from dataclasses import dataclass, field
from .const import ACTOR_ROLES, LIVE_CHANNELS
from .core import Differential, finite_number

SOLAR_ROLES = {
    "house": ("collector_house", "cellar_lower", "cellar_upper"),
    "garage": ("collector_garage", "garage_lower", "garage_middle", "garage_upper"),
}

@dataclass
class SolarLive:
    channel: str
    model: Differential = field(default_factory=Differential)
    seeded: bool = False
    expected: bool | None = None
    pending: bool | None = None
    deadline: float = 0.0
    fault: str | None = None
    last_command: str | None = None

    def suspend(self):
        self.model.reset()
        self.seeded = False
        self.expected = None
        self.pending = None
        self.deadline = 0

    def fail(self, reason):
        self.suspend()
        self.fault = reason

    def plan(self, cfg, now, initializing, values, readings, permit, permit_age):
        """Return (status, target state or None); never override protection."""
        c = self.channel
        p = f"live_{c}_"
        actor = f"{c}_solar_pump"
        entity = cfg.get(actor)
        if cfg.get("operation_mode") != "live":
            self.suspend()
            return "Simulation", None
        if not cfg.get(p+"enabled"):
            self.suspend()
            return "Nicht für Live freigegeben", None
        if self.fault:
            return self.fault, None
        if initializing:
            self.suspend()
            return "Initialisierung – keine Schaltung", None
        if not cfg.get(p+"confirmed"):
            self.suspend()
            return "Gesperrt: lokale Schutzfunktionen / Schaltzuständigkeit nicht bestätigt", None
        if not isinstance(entity, str) or not entity.startswith("switch.") or sum(cfg.get(k)==entity for k in ACTOR_ROLES)!=1:
            self.suspend()
            return "Gesperrt: eindeutiger Solaraktor fehlt", None
        permit_entity = cfg.get(p+"permit")
        if not isinstance(permit_entity, str) or not permit_entity.startswith("binary_sensor.") or permit_entity == cfg.get("wood_active"):
            self.suspend()
            return "Gesperrt: echte lokale Reglerfreigabe fehlt", None
        max_age = finite_number(cfg.get("live_stale_s"))
        if max_age is None or not 15 <= max_age <= 180:
            self.suspend()
            return "Gesperrt: Meldealtergrenze ungültig", None
        if permit is not True or permit_age is None or permit_age > max_age:
            self.suspend()
            return "Gesperrt: lokale Reglerfreigabe fehlt oder ist nicht aktuell", None
        roles = SOLAR_ROLES[c]
        if any(values.get(k) is None or readings.get(k,{}).get("age_s") is None
               or readings[k]["age_s"] > max_age for k in roles):
            self.suspend()
            return "Gesperrt: Temperaturmeldungen fehlen oder sind zu alt", None
        limits = [finite_number(cfg.get(p+k)) for k in ("store_max","collector_min","collector_max")]
        if any(l is None for l in limits) or not (0 < limits[0] <= 105 and -60 <= limits[1] < limits[2] <= 300):
            self.suspend()
            return "Gesperrt: fachlich bestätigte Betriebsgrenzen fehlen", None
        store_max, collector_min, collector_max = limits
        if any(values[k] >= store_max for k in roles[1:]) or not collector_min < values[roles[0]] < collector_max:
            self.suspend()
            return "Gesperrt: außerhalb bestätigter normaler Betriebsgrenzen – lokale Regelung zuständig", None
        actual = values.get(actor)
        if type(actual) is not bool:
            self.suspend()
            return "Gesperrt: Aktorzustand nicht verfügbar", None
        if self.pending is not None:
            if actual == self.pending:
                self.expected = actual
                self.pending = None
                return "HA-Schaltmeldung bestätigt (kein Laufnachweis)", None
            if now >= self.deadline:
                self.fail("Gesperrt: Schaltmeldung nicht bestätigt; Konfiguration prüfen")
                return self.fault, None
            return "Warte auf HA-Schaltmeldung", None
        if self.seeded and self.expected != actual:
            self.fail("Gesperrt: externe Zustandsänderung – Schaltzuständigkeit prüfen")
            return self.fault, None
        if not self.seeded:
            self.model.reset()
            self.model.active = actual
            self.seeded = True
            self.expected = actual
        prefix = f"solar_{c}"
        delta = values[roles[0]] - values[roles[1]]
        if max(values[k] for k in roles[1:]) >= cfg[f"solar_{c}_normal_max"]:
            delta = min(delta, cfg[prefix+"_off"])
        target = self.model.update(delta, now, cfg[prefix+"_on"], cfg[prefix+"_off"], cfg[prefix+"_start_s"], cfg[prefix+"_stop_s"])
        if target != actual:
            return "Live-Modell fordert Schaltung an", target
        if self.model.pending_since is not None:
            return "Live – Differenzverzögerung läuft", None
        return "Live – HA-Zustand entspricht Modell", None

    def sent(self, target, now):
        self.pending = target
        self.deadline = now + 20
        self.last_command = "EIN" if target else "AUS"

@dataclass
class CirculationLive:
    """Normal circulation only. Independent local authority required on every command."""
    actor: str
    controller: SolarLive = field(init=False)
    fresh_since: float|None = None

    def __post_init__(self):
        self.controller=SolarLive(self.actor)

    @property
    def fault(self):
        return self.controller.fault

    @property
    def last_command(self):
        return self.controller.last_command

    def suspend(self):
        self.controller.suspend()
        self.fresh_since=None

    def fail(self, reason):
        self.suspend()
        self.controller.fail(reason)

    def sent(self,target,now):
        self.controller.sent(target,now)

    def plan(self,cfg,now,initializing,values,readings,permit,permit_age,decision,room_fresh):
        from .const import NORMAL_LIVE_ACTORS
        a=self.actor
        p=f"live_{a}_"
        c=self.controller
        e=cfg.get(a)
        def block(msg):
            self.suspend()
            return msg,None
        if a not in NORMAL_LIVE_ACTORS or cfg.get("operation_mode")!="live":
            return block("Simulation")
        if not cfg.get(p+"enabled"):
            return block("Nicht für Live freigegeben")
        if c.fault:
            return c.fault,None
        if initializing:
            return block("Initialisierung")
        if not cfg.get(p+"confirmed"):
            return block("Gesperrt: unabhängige Schutz-/Ausfallregelung und hydraulische Eignung nicht bestätigt")
        if not isinstance(e,str) or not e.startswith("switch.") or sum(cfg.get(k)==e for k in ACTOR_ROLES)!=1:
            return block("Gesperrt: eindeutiger Aktor fehlt")
        perm=cfg.get(p+"permit")
        if not isinstance(perm,str) or not perm.startswith("binary_sensor.") or perm in [cfg.get(k) for k in ("wood_active","heating_demand_1","heating_demand_2","heating_demand_3","dhw_demand","dhw_circulation_demand")]:
            return block("Gesperrt: getrennte echte lokale Reglerfreigabe fehlt")
        age=finite_number(cfg.get("live_stale_s"))
        if age is None or not 15<=age<=180 or permit is not True or permit_age is None or permit_age>age:
            return block("Gesperrt: lokale Freigabe fehlt oder ist nicht aktuell")
        required=["cellar_upper","cellar_lower"]
        if a.startswith("garage_"):
            required += ["garage_upper","garage_middle","garage_lower"]
        if any(values.get(k) is None or readings.get(k,{}).get("age_s") is None or readings[k]["age_s"]>age for k in required):
            return block("Gesperrt: Temperaturmeldungen fehlen oder sind zu alt")
        cellar_limit=finite_number(cfg.get("live_house_store_max"))
        garage_limit=finite_number(cfg.get("live_garage_store_max"))
        if cellar_limit is None or not 0<cellar_limit<=105 or max(values[k] for k in required[:2])>=cellar_limit:
            return block("Gesperrt: bestätigte Kellergrenze fehlt oder erreicht")
        if a.startswith("garage_") and (garage_limit is None or not 0<garage_limit<=105 or max(values[k] for k in required[2:])>=garage_limit):
            return block("Gesperrt: bestätigte Garagengrenze fehlt oder erreicht")
        desired=decision.get("state")
        if type(desired) is not bool or decision.get("age_unconfirmed"):
            return block("Gesperrt: Modellanforderung nicht verifiziert")
        if a.startswith("heating_pump_") and not room_fresh.get(int(a[-1]),False):
            return block("Gesperrt: Heizbedarf nicht aktuell bestätigt")
        if a.startswith("garage_") and not all(room_fresh.get(i,False) for i in (1,2,3)):
            return block("Gesperrt: Heizbedarf aller Kreise nicht aktuell bestätigt")
        if a == "garage_load_pump":
            for k in ("wood_active","oil_enable"):
                if values.get(k) is None or readings.get(k,{}).get("age_s") is None or readings[k]["age_s"]>age:
                    return block("Gesperrt: Wärmequellenstatus nicht aktuell")
            if values.get("wood_active") is not True:
                for k in ("collector_house","house_solar_pump"):
                    if values.get(k) is None or readings.get(k,{}).get("age_s") is None or readings[k]["age_s"]>age:
                        return block("Gesperrt: Solar-Wärmequelle nicht aktuell")
        actual=values.get(a)
        if type(actual) is not bool:
            return block("Gesperrt: Aktorzustand unbekannt")
        if a.startswith("garage_"):
            other="garage_unload_pump" if a=="garage_load_pump" else "garage_load_pump"
            if values.get(other) is None or (values[other] is True and (desired or actual)):
                return block("Gesperrt: Gegenrichtung nicht sicher AUS")
        if c.pending is not None:
            if actual==c.pending:
                c.expected=actual
                c.pending=None
                return "HA-Schaltmeldung bestätigt (kein Laufnachweis)",None
            if now>=c.deadline:
                self.fail("Gesperrt: fehlende Schaltmeldung")
                return self.fault,None
            return "Warte auf HA-Schaltmeldung",None
        if c.seeded and c.expected!=actual:
            self.fail("Gesperrt: externe Zustandsänderung – Schaltzuständigkeit prüfen")
            return self.fault,None
        if not c.seeded:
            c.seeded=True
            c.expected=actual
        if a=="garage_load_pump":
            source_ready=values.get("wood_active") is True or (values.get("house_solar_pump") is True and values["collector_house"]>values["cellar_lower"])
            if not source_ready or min(values[k] for k in required[:2])<cfg["load_min"]:
                self.fresh_since=None
            elif self.fresh_since is None:
                self.fresh_since=now
        if desired==actual:
            return "Live – HA-Zustand entspricht Modell",None
        # Loading requires a fresh confirmed interval, even if the advisory model used older reports.
        if a=="garage_load_pump" and desired and (self.fresh_since is None or now-self.fresh_since<cfg["load_delay_s"]):
            return "Live – bestätigte Beladewartezeit läuft",None
        return "Live-Modell fordert Schaltung an",desired
