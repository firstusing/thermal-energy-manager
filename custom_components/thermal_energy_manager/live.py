"""Normal solar-load requests only, subordinate to independent local protection."""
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
