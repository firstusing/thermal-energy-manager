"""Pure validation of reported telemetry; not a physical sensor proof."""
from .core import finite_number


def normalize_reading(raw, unit, kind, age, max_age, collector=False):
    """Return a normalized value and a human-readable quality reason."""
    if raw is None or raw in ("unknown", "unavailable"):
        return None, "Nicht verfügbar"
    if kind in ("switch", "binary"):
        if raw in ("on", "off"):
            return raw == "on", "HA-Schaltmeldung; keine physische Rückmeldung"
        return None, "Unbekannter Schaltzustand"
    if age is None or age > max_age:
        return None, "HA-Messwert veraltet"
    value = finite_number(raw)
    if value is None:
        return None, "Kein gültiger Zahlenwert"
    unit = (unit or "").strip() if isinstance(unit, (str, type(None))) else ""
    if kind == "temperature":
        if unit in ("°F", "° F"):
            value = (value - 32) * 5 / 9
        elif unit not in ("°C", "° C"):
            return None, "Temperatur-Einheit fehlt oder ist nicht °C/°F"
        # Plausibility check only, cannot validate operation or safety.
        limit = 300 if collector else 105
        if not -60 <= value <= limit:
            return None, "Temperatur unplausibel"
        return round(value, 3), "HA-Messwert"
    if kind == "power":
        if unit == "kW":
            value *= 1000
        elif unit != "W":
            return None, "Leistungseinheit fehlt oder ist nicht W/kW"
        if value < 0:
            return None, "Negativer Wert; positive Bezugs-/Einspeisewerte erwartet"
        if finite_number(value) is None:
            return None, "Leistungswert unplausibel"
        return round(value, 2), "HA-Messwert"
    return None, "Unbekannter Messwerttyp"
