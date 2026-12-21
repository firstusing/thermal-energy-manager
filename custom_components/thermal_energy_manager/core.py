"""Pure, deterministic advisory rules. No Home Assistant or actuator access."""
from dataclasses import dataclass
from math import isfinite
from typing import Optional


def finite_number(value):
    """Safely parse a finite numeric value without inventing a fallback."""
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if isfinite(result) else None


def estimated_energy(temperatures, volume_l, reference_c):
    """Idealized sensible heat above a reference, equal-volume zones."""
    values = [finite_number(t) for t in temperatures]
    volume = finite_number(volume_l)
    reference = finite_number(reference_c)
    if not values or any(t is None for t in values) or volume is None or volume <= 0 or reference is None:
        return None
    return round(volume * 0.001163 * sum(max(0, t-reference) for t in values)/len(values), 2)


@dataclass
class Differential:
    """Advisory demand with independent, continuous on/off timers."""
    active: bool = False
    pending_since: Optional[float] = None

    def reset(self):
        self.active = False
        self.pending_since = None

    def update(self, delta, now, on, off, start_s, stop_s):
        if delta is None:
            self.reset()
            return None
        condition = delta <= off if self.active else delta >= on
        if not condition:
            self.pending_since = None
        else:
            if self.pending_since is None:
                self.pending_since = now
            delay = stop_s if self.active else start_s
            if now - self.pending_since >= delay:
                self.active = not self.active
                self.pending_since = None
        return self.active


@dataclass
class StorageRelease:
    """Normal excess-heat eligibility; not a safety or pump control rule."""
    active: bool = False
    since: Optional[float] = None

    def reset(self):
        self.active = False
        self.since = None

    def update(self, upper, lower, renewable, now, minimum, pause, delay_s):
        if upper is None or lower is None or renewable is None:
            self.reset()
            return None
        if not renewable:
            self.reset()
            return False
        coldest = min(upper, lower)
        if self.active:
            if coldest <= pause:
                self.reset()
            return self.active
        if coldest < minimum:
            self.since = None
            return False
        if self.since is None:
            self.since = now
        if now-self.since >= delay_s:
            self.active = True
        return self.active
