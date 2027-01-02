"""Both garage transfer pumps as one pair: one alone moves too little water, so they always run together.

Coupling only needs both switch reports. Starting or stopping the pair for the plant model
additionally needs every live gate. A single running pump is never the accepted end state.
"""
from dataclasses import dataclass
from .const import ACTOR_ROLES, TRANSFER_PUMPS
from .core import finite_number

CONFIRM_S = 20
MAX_ATTEMPTS = 3
RETRY_OFF_S = 60
CELLAR = ("cellar_upper", "cellar_lower")
GARAGE = ("garage_upper", "garage_middle", "garage_lower")
EXTERNAL = "Gesperrt: externe Zustandsänderung – Schaltzuständigkeit prüfen (Kopplung bleibt aktiv)"


@dataclass
class TransferPair:
    expected: bool | None = None
    pending: bool | None = None
    deadline: float = 0.0
    attempts: int = 0
    fault: str | None = None
    last_command: str | None = None
    fresh_since: float | None = None
    coupling: bool = False

    def suspend(self):
        self.expected = self.pending = self.fresh_since = None
        self.attempts = 0

    def sent(self, target, now):
        self.attempts = self.attempts + 1 if self.pending == target else 1
        self.pending = target
        self.deadline = now + (RETRY_OFF_S if not target and self.attempts > MAX_ATTEMPTS else CONFIRM_S)
        self.last_command = "EIN" if target else "AUS"

    def _couple(self, now, state, permits):
        """Return (status, target) while the pair needs attention, else None."""
        on_allowed = all(p[0] is not False for p in permits.values())
        if self.pending is not None:
            if all(s is self.pending for s in state):
                self.expected = self.pending
                self.pending = None
                self.attempts = 0
                return "HA-Schaltmeldung beider Pumpen bestätigt (kein Laufnachweis)", None
            if now < self.deadline:
                return "Warte auf HA-Schaltmeldung beider Pumpen", None
            if self.pending and (self.attempts >= MAX_ATTEMPTS or not on_allowed):
                self.fault = "Gesperrt: nicht beide Transferpumpen melden EIN – Paar wird ausgeschaltet"
                return self.fault, False
            if not self.pending and self.attempts >= MAX_ATTEMPTS:
                self.fault = "Gesperrt: nicht beide Transferpumpen melden AUS – Ausschalten wird wiederholt"
            return "Schaltmeldung fehlt – Befehl an beide Pumpen wird wiederholt", self.pending
        if any(type(s) is not bool for s in state):
            return "Gesperrt: Zustand einer Transferpumpe unbekannt", None
        if state[0] != state[1]:
            # After a restart the earlier state is unknown: one pump running means both run.
            target = self.expected is not True
            if self.expected is not None:
                self.fault = EXTERNAL
            if target and not on_allowed:
                return "Nur eine Transferpumpe läuft – lokale Freigabe meldet AUS, kein Einschalten", None
            return f"Nur eine Transferpumpe meldet EIN – beide werden {'ein' if target else 'aus'}geschaltet", target
        if self.expected is not None and state[0] != self.expected:
            self.fault = EXTERNAL
        self.expected = state[0]
        return None

    def _gate(self, cfg, values, readings, permits, room_fresh):
        for a in TRANSFER_PUMPS:
            perm = cfg.get(f"live_{a}_permit")
            if not isinstance(perm, str) or not perm.startswith("binary_sensor.") or perm in [cfg.get(k) for k in (
                    "wood_active", "heating_demand_1", "heating_demand_2", "heating_demand_3", "dhw_demand", "dhw_circulation_demand")]:
                return "Gesperrt: getrennte echte lokale Reglerfreigabe fehlt"
        age = finite_number(cfg.get("live_stale_s"))
        if age is None or not 15 <= age <= 180 or any(p is not True or a is None or a > age for p, a in permits.values()):
            return "Gesperrt: lokale Freigabe einer Transferpumpe fehlt oder ist nicht aktuell"
        if not all(self._fresh(k, values, readings, age) for k in CELLAR + GARAGE):
            return "Gesperrt: Temperaturmeldungen fehlen oder sind zu alt"
        for key, zones, name in (("live_house_store_max", CELLAR, "Kellergrenze"), ("live_garage_store_max", GARAGE, "Garagengrenze")):
            limit = finite_number(cfg.get(key))
            if limit is None or not 0 < limit <= 105 or max(values[k] for k in zones) >= limit:
                return f"Gesperrt: bestätigte {name} fehlt oder erreicht"
        if not all(room_fresh.get(i, False) for i in (1, 2, 3)):
            return "Gesperrt: Heizbedarf aller Kreise nicht aktuell bestätigt"
        return None

    @staticmethod
    def _fresh(key, values, readings, age):
        reported = readings.get(key, {}).get("age_s")
        return values.get(key) is not None and reported is not None and reported <= age

    def _load_waiting(self, cfg, now, values, readings):
        """Loading needs its own continuously confirmed interval with a current heat source."""
        age = cfg["live_stale_s"]
        fresh = all(self._fresh(k, values, readings, age) for k in ("wood_active", "oil_enable"))
        solar = (all(self._fresh(k, values, readings, age) for k in ("collector_house", "house_solar_pump"))
                 and values["house_solar_pump"] is True and values["collector_house"] > values["cellar_lower"])
        if not fresh or not (values["wood_active"] is True or solar) or min(values[k] for k in CELLAR) < cfg["load_min"]:
            self.fresh_since = None
        elif self.fresh_since is None:
            self.fresh_since = now
        return self.fresh_since is None or now-self.fresh_since < cfg["load_delay_s"]

    def plan(self, cfg, now, initializing, values, readings, permits, decisions, room_fresh, blocked=False):
        """Return (status, target for BOTH pumps or None)."""
        self.coupling = False
        def block(msg):
            self.suspend()
            return msg, None
        if cfg.get("operation_mode") != "live":
            return block("Simulation")
        enabled = [bool(cfg.get(f"live_{a}_enabled")) for a in TRANSFER_PUMPS]
        if not any(enabled):
            return block("Nicht für Live freigegeben")
        if not all(enabled):
            return block("Gesperrt: beide Transferpumpen müssen für Live freigegeben sein")
        if not all(cfg.get(f"live_{a}_confirmed") for a in TRANSFER_PUMPS):
            return block("Gesperrt: unabhängige Schutz-/Ausfallregelung und hydraulische Eignung nicht für beide bestätigt")
        entities = [cfg.get(a) for a in TRANSFER_PUMPS]
        if any(not isinstance(e, str) or not e.startswith("switch.") or sum(cfg.get(k) == e for k in ACTOR_ROLES) != 1 for e in entities):
            return block("Gesperrt: zwei eindeutige Aktoren fehlen")

        state = [values.get(a) for a in TRANSFER_PUMPS]
        result = self._couple(now, state, permits)
        if result:
            self.coupling = True
            self.fresh_since = None
            return result
        if blocked:
            self.fault = "Gesperrt: Protokoll oder vorherige Datenaktualisierung fehlgeschlagen (Kopplung bleibt aktiv)"
        if self.fault:
            return self.fault, None
        if initializing:
            self.fresh_since = None
            return "Initialisierung", None
        reason = self._gate(cfg, values, readings, permits, room_fresh)
        if reason:
            self.fresh_since = None
            return reason, None
        load, unload = (decisions.get(a, {}) for a in TRANSFER_PUMPS)
        wanted = (load.get("state"), unload.get("state"))
        if load.get("age_unconfirmed") or unload.get("age_unconfirmed") or (True not in wanted and None in wanted):
            self.fresh_since = None
            return "Gesperrt: Modellanforderung nicht verifiziert", None
        waiting = self._load_waiting(cfg, now, values, readings)
        target = True in wanted
        if target == state[0]:
            return "Live – beide Pumpen entsprechen dem Modell", None
        if target and wanted[1] is not True and waiting:
            return "Live – bestätigte Beladewartezeit läuft", None
        return "Live-Modell fordert Schaltung beider Transferpumpen an", target
