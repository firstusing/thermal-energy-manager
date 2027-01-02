"""Result of the trial run: lasting deviations, kept apart from the busy journal."""
from datetime import datetime, timedelta
from .plant import DEVIATION_S, GROUPS

MAX_DEVIATIONS = 200
MAX_STEP_S = 60  # longer gaps (restart, stalled loop) do not count as compared time


def _time(value):
    try:
        return datetime.fromisoformat(value).tzinfo is not None
    except (TypeError, ValueError):
        return False


class Trial:
    def __init__(self, stored=None):
        stored = stored if isinstance(stored, dict) else {}
        self.started = stored["started"] if _time(stored.get("started")) else None
        raw = stored.get("deviations")
        self.deviations = [
            # A deviation that was open at a restart has no known end.
            {**d, "open": False} for d in (raw if isinstance(raw, list) else [])
            if isinstance(d, dict) and d.get("group") in GROUPS and _time(d.get("start")) and (d.get("end") is None or _time(d["end"]))
            and type(d.get("target")) is bool and isinstance(d.get("detail"), str)][-MAX_DEVIATIONS:]
        self.groups = {}
        for g in GROUPS:
            old = stored.get("groups", {}).get(g) if isinstance(stored.get("groups"), dict) else None
            old = old if isinstance(old, dict) else {}
            self.groups[g] = {k: old[k] if type(old.get(k)) in (int, float) and old[k] >= 0 else 0 for k in ("compared_s", "starts")}
        self._last = {}
        self._open = {}

    def observe(self, group, deviation, target, states, detail, now, utc):
        """Count one comparison. Return True when the list of deviations changed."""
        if self.started is None:
            self.started = utc.isoformat()
        known = all(type(s) is bool for s in states)
        last = self._last.get(group)
        running = any(states) if known else None
        if known and target is not None and last:
            self.groups[group]["compared_s"] += min(max(now-last[0], 0), MAX_STEP_S)
        if last and last[1] is False and running:
            self.groups[group]["starts"] += 1
        self._last[group] = (now, running if known else last[1] if last else None)
        entry = self._open.get(group)
        if entry and deviation and entry["target"] is target:
            return False
        changed = self._close(group, utc)
        if deviation:
            entry = {"group": group, "start": (utc-timedelta(seconds=DEVIATION_S)).isoformat(), "end": None,
                     "target": target, "detail": detail, "open": True}
            self._open[group] = entry
            self.deviations = [*self.deviations, entry][-MAX_DEVIATIONS:]
            changed = True
        return changed

    def pause(self, group, utc):
        """No comparison possible at the moment."""
        self._last.pop(group, None)
        return self._close(group, utc)

    def _close(self, group, utc):
        entry = self._open.pop(group, None)
        if entry is None:
            return False
        entry.update(end=utc.isoformat(), open=False)
        return True

    def data(self):
        return {"started": self.started, "deviations": [dict(d) for d in self.deviations],
                "groups": {g: dict(v) for g, v in self.groups.items()}}
