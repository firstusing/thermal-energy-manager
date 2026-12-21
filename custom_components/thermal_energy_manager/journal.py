"""Bounded event journal, independent of HA and actuator commands."""
from datetime import datetime, timedelta, timezone

RETENTION_DAYS = 90
MAX_EVENTS = 10000


class Journal:
    def __init__(self, events=None):
        self.events = []
        self.previous = {}
        for event in events or []:
            if not isinstance(event, dict) or not all(isinstance(event.get(k), str) for k in ("at", "key", "title", "detail", "level")):
                continue
            try:
                at = datetime.fromisoformat(event["at"])
            except (TypeError, ValueError):
                continue
            if at.tzinfo is None:
                continue
            self.events.append(dict(event))
        self.events.sort(key=lambda e: datetime.fromisoformat(e["at"]))
        self.prune(datetime.now(timezone.utc))

    def prune(self, now):
        cutoff = now - timedelta(days=RETENTION_DAYS)
        previous = len(self.events)
        self.events = [e for e in self.events if datetime.fromisoformat(e["at"]) >= cutoff][-MAX_EVENTS:]
        return len(self.events) != previous

    def observe(self, key, fingerprint, title, detail, now, level="info"):
        if key in self.previous and self.previous[key] == fingerprint:
            return False
        self.previous[key] = fingerprint
        self.events.append({"at": now.isoformat(), "key": key, "title": title,
                            "detail": detail, "level": level})
        if len(self.events) > MAX_EVENTS:
            self.events = self.events[-MAX_EVENTS:]
        return True

    def recent(self, limit=200):
        return list(reversed(self.events[-limit:]))
