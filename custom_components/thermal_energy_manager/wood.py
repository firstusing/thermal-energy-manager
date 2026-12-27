"""Solid fuel boiler pump: delayed start, minimum run time, delayed stop.

Differs on purpose from the other live modules: an external state change (the local
Shelly fallback) is adopted and a failed command is retried. A latched fault would
leave a burning boiler without heat removal.
"""
from dataclasses import dataclass
from .const import ACTOR_ROLES
from .core import finite_number

ACTOR = "wood_pump"
CONTACT = "wood_active"
MAX_START_S = 120  # stays below the 180 s of the local fallback script
RETRY_S = 20
WARN_ATTEMPTS = 3


@dataclass
class WoodPump:
    hot_since: float | None = None
    cool_since: float | None = None
    run_since: float | None = None
    pending: bool | None = None
    deadline: float = 0.0
    attempts: int = 0
    last_command: str | None = None

    @property
    def fault(self):
        return "Schaltmeldung fehlt – Befehl wird wiederholt" if self.attempts >= WARN_ATTEMPTS else None

    def clear_pending(self):
        self.pending = None
        self.deadline = 0.0
        self.attempts = 0

    def evaluate(self, cfg, now, contact, pump):
        """Track the timers in every mode. Return (state, reason, detail, remaining_s)."""
        if contact is True:
            self.cool_since = None
            if self.hot_since is None:
                self.hot_since = now
        elif contact is False:
            self.hot_since = None
            if self.cool_since is None:
                self.cool_since = now
        else:
            # A gap never counts as cooled down, but does not restart the start delay.
            self.cool_since = None
        if pump is not True:
            self.run_since = None
        elif self.run_since is None:
            self.run_since = now

        start, minimum, stop = (finite_number(cfg.get(k)) for k in ("wood_start_s", "wood_min_run_s", "wood_stop_s"))
        if any(v is None or v < 0 for v in (start, minimum, stop)):
            return None, "invalid", "Zeitparameter der Feststoffpumpe ungültig.", None
        start = min(start, MAX_START_S)
        if type(pump) is not bool:
            return None, "pump_unknown", "Schaltmeldung der Feststoffpumpe fehlt.", None
        if contact is None:
            return (True if pump else None), "contact_unknown", "Temperaturkontakt nicht verfügbar; keine Ausschaltung.", None
        if contact:
            if pump:
                return True, "hot", "60-°C-Kontakt aktiv; Pumpe läuft.", None
            wait = start-(now-self.hot_since)
            if wait > 0:
                return False, "start_delay", "60-°C-Kontakt aktiv; Einschaltverzögerung läuft.", round(wait)
            return True, "start", "60-°C-Kontakt aktiv; Einschaltverzögerung abgelaufen.", None
        if not pump:
            return False, "idle", "60-°C-Kontakt nicht aktiv; Pumpe aus.", None
        wait = max(minimum-(now-self.run_since), stop-(now-self.cool_since))
        if wait > 0:
            return True, "run_on", "Kontakt nicht aktiv; Mindestlaufzeit oder Nachlauf läuft.", round(wait)
        return False, "stop", "Mindestlaufzeit und Nachlauf abgelaufen.", None

    def plan(self, cfg, now, desired, pump, detail):
        """Return (status, command or None)."""
        def block(message):
            self.clear_pending()
            return message, None
        if cfg.get("operation_mode") != "live":
            return block("Simulation")
        if not cfg.get("live_wood_pump_enabled"):
            return block("Nicht für Live freigegeben")
        if not cfg.get("live_wood_pump_confirmed"):
            return block("Gesperrt: lokale Notfallschaltung nicht als getestet bestätigt")
        entity, contact = cfg.get(ACTOR), cfg.get(CONTACT)
        if not isinstance(entity, str) or not entity.startswith("switch.") or sum(cfg.get(k) == entity for k in ACTOR_ROLES) != 1:
            return block("Gesperrt: eindeutiger Aktor fehlt")
        if not isinstance(contact, str) or not contact.startswith("binary_sensor."):
            return block("Gesperrt: Temperaturkontakt fehlt")
        if type(desired) is not bool or type(pump) is not bool or desired == pump:
            return block(f"Live – {detail}")
        if self.pending == desired and now < self.deadline:
            return "Warte auf HA-Schaltmeldung", None
        if self.pending != desired:
            self.clear_pending()
        return "Live-Modell fordert Schaltung an", desired

    def sent(self, target, now):
        self.pending = target
        self.deadline = now+RETRY_S
        self.attempts += 1
        self.last_command = "EIN" if target else "AUS"
