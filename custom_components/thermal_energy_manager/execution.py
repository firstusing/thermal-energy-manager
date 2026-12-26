"""Bounded execution TEST against a dedicated virtual helper, never plant actuators."""
from dataclasses import dataclass
from .const import TEST_HELPER, TEST_DURATION_S

@dataclass
class ExecutionTest:
    until: float = 0.0
    status: str = "Nicht gestartet"
    last_command: str | None = None

    def stop(self, reason="Test beendet"):
        self.until = 0.0
        self.status = reason

    def arm(self, now, config, helper_state, confirmed):
        if config.get("operation_mode") != "execution_test":
            raise ValueError("Ausführungstest ist in der Konfiguration nicht aktiviert.")
        if confirmed is not True:
            raise ValueError("Bitte bestätigen, dass der Testhelfer keine Anlage steuert.")
        if helper_state not in ("on", "off"):
            raise ValueError(f"{TEST_HELPER} fehlt oder ist nicht verfügbar.")
        if TEST_HELPER in config.values():
            raise ValueError("Testhelfer darf nicht als Anlagenmessstelle zugeordnet sein.")
        self.until = now + TEST_DURATION_S
        self.status = "Test gestartet; wartet auf nächste Modellberechnung"
        self.last_command = None

    def plan(self, now, config, decisions, initializing, helper_state):
        """Return a literal helper service name, never an entity or arbitrary action."""
        if config.get("operation_mode") != "execution_test":
            self.stop("Nur lesend")
            return None
        if self.until <= 0:
            if self.status == "Nur lesend":
                self.status = "Bereit, nicht gestartet"
            return None
        if now >= self.until:
            self.stop("Testzeit abgelaufen")
            return None
        if TEST_HELPER in config.values() or helper_state not in ("on", "off"):
            self.stop("Testhelfer fehlt, ist nicht verfügbar oder als Anlagenmessstelle zugeordnet")
            return None
        if initializing:
            self.status = "Warte auf Initialisierung"
            return None
        decision = decisions.get(config.get("execution_model"), {})
        desired = decision.get("state")
        if type(desired) is not bool or decision.get("age_unconfirmed"):
            self.status = "Keine Ausführung: Modellwert unklar oder Aktualität offen"
            return None
        # A pending on/off timer does not produce a new command until resolved;
        # the established model state is still mirrored if confirmed.
        target = "on" if desired else "off"
        if helper_state == target:
            self.status = "Testhelfer entspricht dem Modell"
            return None
        self.status = f"Testhelfer soll {'EIN' if desired else 'AUS'} werden"
        return "turn_on" if desired else "turn_off"

    def snapshot(self, now, config, helper_state):
        remaining = max(0, int(self.until-now))
        return {"configured": config.get("operation_mode") == "execution_test",
                "armed": self.until > now, "remaining_s": remaining,
                "model": config.get("execution_model"), "helper": TEST_HELPER,
                "helper_state": helper_state, "status": self.status, "last_command": self.last_command}
