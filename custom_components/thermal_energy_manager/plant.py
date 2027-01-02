"""Main plant control: the proven rules of the former Home Assistant automation.

Groups are always switched together. Commands are repeated, never latched: a locked
module would leave the plant without control. The solid fuel pump stays in wood.py.
Pure logic; the coordinator reads states and sends the commands.
"""
from dataclasses import dataclass, field
from .const import ACTOR_ROLES
from .core import finite_number
from .strategy import in_window

GROUPS = {
    "oil": ("oil_enable",),
    "transfer": ("garage_load_pump", "garage_unload_pump"),
    "solar_house": ("house_solar_pump", "layer_pump"),
    "solar_garage": ("garage_solar_pump",),
}
GROUP_LABELS = {
    "oil": "Ölheizung", "transfer": "Transferpumpen (Paar)",
    "solar_house": "Solar Haus mit Schichtpumpe", "solar_garage": "Solar Garage",
}
ACTORS = tuple(a for roles in GROUPS.values() for a in roles)
TEMPERATURES = ("cellar_upper", "cellar_lower", "garage_upper", "garage_lower", "collector_house", "collector_garage")
REQUIRED = (*ACTORS, *TEMPERATURES, "wood_pump", "wood_active", "legacy_controller")
OIL_TARGET_FALLBACK = 60.0
CONFIRM_S = 20
RETRY_S = 60
WARN_ATTEMPTS = 3
DEVIATION_S = 150  # the former automation runs every 120 s


def missing_roles(cfg):
    """Required assignments that are empty, of the wrong type or used twice."""
    missing = [k for k in REQUIRED if not isinstance(cfg.get(k), str) or not cfg.get(k)]
    for actor in (*ACTORS, "wood_pump"):
        entity = cfg.get(actor)
        if actor not in missing and (not entity.startswith("switch.") or sum(cfg.get(k) == entity for k in ACTOR_ROLES) != 1):
            missing.append(actor)
    return missing


def differential(delta, on, off):
    """True/False outside the hysteresis band, None inside it (keep the present state)."""
    return True if delta > on else False if delta < off else None


def kelvin(delta):
    return f"{delta:+.1f} K".replace(".", ",")


@dataclass
class Group:
    """Delay, command repetition and comparison for one set of switches."""
    wanted_since: float | None = None
    wanted: bool | None = None
    pending: bool | None = None
    deadline: float = 0.0
    attempts: int = 0
    last_command: str | None = None
    deviation_since: float | None = None

    @property
    def fault(self):
        return "Schaltmeldung fehlt – Befehl wird wiederholt" if self.attempts >= WARN_ATTEMPTS else None

    def clear(self):
        self.pending = None
        self.attempts = 0

    def target(self, wanted, delay, states, now):
        """Return (target, remaining delay). None means no statement is possible."""
        if any(type(s) is not bool for s in states):
            self.wanted = self.wanted_since = None
            return None, None
        # One running switch counts as running, so a group never stays split.
        current = any(states)
        if wanted is None or wanted == current:
            self.wanted = self.wanted_since = None
            return current, None
        if self.wanted != wanted or self.wanted_since is None:
            self.wanted, self.wanted_since = wanted, now
        remaining = delay-(now-self.wanted_since)
        return (current, round(remaining)) if remaining > 0 else (wanted, None)

    def command(self, target, states, now):
        """Return (status, command or None)."""
        if target is None:
            self.clear()
            return "Schaltzustand unbekannt – keine Schaltung", None
        if all(s is target for s in states):
            self.clear()
            return "Live – Schaltzustand entspricht TEM", None
        if self.pending == target and now < self.deadline:
            return "Warte auf HA-Schaltmeldung", None
        if self.pending != target:
            self.clear()
        return "TEM schaltet", target

    def sent(self, target, now):
        self.pending = target
        self.attempts += 1
        self.deadline = now+(CONFIRM_S if self.attempts < WARN_ATTEMPTS else RETRY_S)
        self.last_command = "EIN" if target else "AUS"

    def deviates(self, target, states, now):
        """True once the real state has differed from TEM for longer than one automation cycle."""
        if target is None or all(s is target for s in states):
            self.deviation_since = None
            return False
        if self.deviation_since is None:
            self.deviation_since = now
        return now-self.deviation_since >= DEVIATION_S


@dataclass
class PlantControl:
    groups: dict = field(default_factory=lambda: {g: Group() for g in GROUPS})
    disinfection_notified: bool = False

    def evaluate(self, cfg, now, hour, values, ages):
        """Return {group: {state, detail, remaining_s}}; state None means no statement."""
        limit = cfg["plant_stale_s"]
        t = {k: values.get(k) if ages.get(k) is not None and ages[k] <= limit else None for k in TEMPERATURES}
        wood = values.get("wood_active")
        upper, lower = t["cellar_upper"], t["cellar_lower"]
        cellar = upper is not None and lower is not None
        disinfection = values.get("disinfection_schedule") is True
        hot = cfg["disinfection_temp"]
        heating_up = disinfection and cellar and min(upper, lower) < hot
        if not disinfection:
            self.disinfection_notified = False
        rules = {
            "oil": self._oil(cfg, hour, values, wood, upper, lower, cellar, disinfection, heating_up),
            "transfer": self._transfer(cfg, t, wood, cellar, disinfection, heating_up),
            "solar_house": self._solar_house(cfg, t, cellar),
            "solar_garage": self._solar_garage(cfg, t),
        }
        result = {}
        for g, (wanted, delay, detail) in rules.items():
            state, remaining = self.groups[g].target(wanted, delay, self.states(g, values), now)
            result[g] = {"state": state, "detail": detail, "remaining_s": remaining}
        return result

    @staticmethod
    def states(group, values):
        return [values.get(a) for a in GROUPS[group]]

    def disinfection_done(self, cfg, values, ages):
        """True once per schedule window, when the oil heater has brought both zones to temperature."""
        zones = [values.get(k) for k in ("cellar_upper", "cellar_lower")
                 if ages.get(k) is not None and ages[k] <= cfg["plant_stale_s"]]
        if (values.get("disinfection_schedule") is not True or self.disinfection_notified or values.get("oil_enable") is not True
                or len(zones) != 2 or any(z is None or z < cfg["disinfection_temp"] for z in zones)):
            return False
        self.disinfection_notified = True
        return True

    @staticmethod
    def _oil(cfg, hour, values, wood, upper, lower, cellar, disinfection, heating_up):
        if wood is not False:
            return False, 0, "Aus: Feststoff aktiv." if wood else "Aus: Feststoffkontakt unbekannt."
        if not cellar:
            return False, 0, "Aus: Kellertemperatur fehlt."
        if disinfection:
            return heating_up, 0, ("Legionellenschutz: Keller wird aufgeheizt." if heating_up
                                   else "Legionellenschutz: beide Kellerzonen haben die Temperatur erreicht.")
        allowed = (values.get("oil_schedule") is True if cfg.get("oil_schedule")
                   else in_window(hour, cfg["oil_day_start_h"], cfg["oil_day_end_h"]))
        if not allowed:
            return False, 0, "Aus: außerhalb des Öl-Zeitplans."
        target = finite_number(values.get("heating_storage_target"))
        target = OIL_TARGET_FALLBACK if target is None else target
        if upper >= target:
            return False, 0, f"Aus: Keller oben hat {target:g} °C erreicht."
        if lower < cfg["oil_lower_start"]:
            return True, 0, f"Ein: Keller oben unter {target:g} °C und unten unter {cfg['oil_lower_start']:g} °C."
        return None, 0, "Zwischen den Schaltschwellen: Zustand bleibt."

    @staticmethod
    def _transfer(cfg, t, wood, cellar, disinfection, heating_up):
        if wood is True:
            return True, 0, "Ein: Feststoff aktiv."
        if wood is None:
            return None, 0, "Feststoffkontakt unbekannt: Zustand bleibt."
        if heating_up:
            return True, 0, "Ein: Legionellenschutz heizt auf."
        if not cellar or t["garage_upper"] is None or t["garage_lower"] is None:
            return False, 0, "Aus: Speichertemperatur fehlt."
        delta = t["garage_upper"]-t["cellar_upper"]
        return (differential(delta, cfg["transfer_on"], cfg["transfer_off"]), cfg["transfer_delay_s"],
                f"Garage oben {kelvin(delta)} gegenüber Keller oben.")

    @staticmethod
    def _solar_house(cfg, t, cellar):
        if cellar and t["cellar_upper"] >= cfg["solar_house_normal_max"]:
            return False, 0, "Aus: Ladeziel im Keller erreicht."
        if not cellar or t["collector_house"] is None:
            return None, 0, "Temperatur fehlt: Zustand bleibt."
        delta = t["collector_house"]-t["cellar_lower"]
        wanted = differential(delta, cfg["solar_house_on"], cfg["solar_house_off"])
        return wanted, cfg["solar_house_start_s" if wanted else "solar_house_stop_s"], f"Kollektor {kelvin(delta)} gegenüber Keller unten."

    @staticmethod
    def _solar_garage(cfg, t):
        if t["collector_garage"] is None or t["garage_lower"] is None:
            return None, 0, "Temperatur fehlt: Zustand bleibt."
        delta = t["collector_garage"]-t["garage_lower"]
        wanted = differential(delta, cfg["solar_garage_on"], cfg["solar_garage_off"])
        return wanted, cfg["solar_garage_start_s" if wanted else "solar_garage_stop_s"], f"Kollektor {kelvin(delta)} gegenüber Garage unten."
