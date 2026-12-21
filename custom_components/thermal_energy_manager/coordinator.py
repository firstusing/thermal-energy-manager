"""Read-only coordinator; all decisions explicitly remain advisory."""
from datetime import timedelta
import logging
from time import monotonic

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import TEMPERATURE_ROLES, BINARY_ROLES, ACTOR_ROLES, POWER_ROLES, DEFAULTS
from .core import Differential, StorageRelease, estimated_energy, finite_number

_LOGGER = logging.getLogger(__name__)


class ThermalCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, _LOGGER, name="Thermal Energy Manager", update_interval=timedelta(seconds=10), config_entry=entry)
        self.config = {**DEFAULTS, **(dict(entry.options) if entry.options else dict(entry.data))}
        self.started = monotonic()
        self.solar = {"house": Differential(), "garage": Differential()}
        self.release = StorageRelease()

    def read(self, key, kind):
        entity = self.config.get(key)
        if not entity:
            return None, "nicht konfiguriert"
        state = self.hass.states.get(entity)
        if state is None or state.state in ("unknown", "unavailable"):
            return None, "nicht verfügbar"
        if kind in ("switch", "binary"):
            return ({"on": True, "off": False}.get(state.state), "Schaltmeldung")
        if kind == "temperature":
            age = (dt_util.utcnow() - getattr(state, "last_reported", state.last_updated)).total_seconds()
            if age > self.config["stale_s"]:
                return None, "HA-Messwert veraltet"
            value = finite_number(state.state)
            if state.attributes.get("unit_of_measurement") != "°C":
                return None, "Einheit nicht °C"
            limit = 300 if key.startswith("collector") else 105
            if value is None or not -60 <= value <= limit:
                return None, "unplausibel"
            return value, "HA-Messwert"
        value = finite_number(state.state)
        age = (dt_util.utcnow() - getattr(state, "last_reported", state.last_updated)).total_seconds()
        if age > self.config["stale_s"] or value is None or value < 0:
            return None, "unplausibel/veraltet"
        unit = state.attributes.get("unit_of_measurement")
        if unit == "kW":
            value *= 1000
        elif unit != "W":
            return None, "Einheit nicht W/kW"
        return value, "HA-Messwert"

    async def _async_update_data(self):
        cfg = self.config
        now = monotonic()
        values, quality = {}, {}
        for roles, kind in ((TEMPERATURE_ROLES, "temperature"), (BINARY_ROLES, "binary"),
                            (ACTOR_ROLES, "switch"), (POWER_ROLES, "power")):
            for role in roles:
                values[role], quality[role] = self.read(role, kind)
        initializing = now-self.started < cfg["startup_s"]
        decisions, delta = {}, {}
        for channel, destination in (("house", "cellar_lower"), ("garage", "garage_lower")):
            roof = values[f"collector_{channel}"]
            store = values[destination]
            delta[channel] = roof-store if roof is not None and store is not None else None
            d = None if initializing else delta[channel]
            if d is None:
                self.solar[channel].reset()
            prefix = f"solar_{channel}"
            decisions[channel] = self.solar[channel].update(
                d, now, cfg[prefix+"_on"], cfg[prefix+"_off"],
                cfg[prefix+"_start_s"], cfg[prefix+"_stop_s"])
        # Solar demand alone is not evidence that heat is available.
        renewable = values["wood_active"]
        if values["house_solar_pump"] is True and decisions["house"] is True:
            renewable = True
        release = self.release.update(
            values["cellar_upper"], values["cellar_lower"], None if initializing else renewable,
            now, cfg["load_min"], cfg["load_pause"], cfg["load_delay_s"])
        warning = []
        for role in ("cellar_upper", "cellar_lower", "garage_upper", "garage_middle", "garage_lower"):
            value = values[role]
            if value is not None and value >= cfg["cellar_warning" if role.startswith("cellar") else "garage_warning"]:
                warning.append(role)
        invalid = [key for key, status in quality.items() if self.config.get(key) and values[key] is None]
        if values["wood_active"] is True and values["wood_pump"] is not True:
            warning.append("wood_pump_unconfirmed")
        energy = estimated_energy(
            [values[k] for k in ("garage_upper", "garage_middle", "garage_lower")],
            cfg["garage_volume"], cfg["energy_reference"])
        surplus = None
        if values["grid_import"] is not None and values["grid_export"] is not None:
            surplus = max(0, values["grid_export"]-values["grid_import"])
        return {
            "values": values, "quality": quality, "initializing": initializing,
            "solar_house_delta": delta["house"], "solar_garage_delta": delta["garage"],
            "solar_house_demand": decisions["house"], "solar_garage_demand": decisions["garage"],
            "garage_release": release, "garage_energy": energy, "grid_surplus": surplus,
            "warnings": warning, "invalid": invalid,
        }
