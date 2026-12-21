"""Shared configuration for the read-only preview."""
DOMAIN = "thermal_energy_manager"
TEMPERATURE_ROLES = (
    "cellar_upper", "cellar_lower", "garage_upper", "garage_middle",
    "garage_lower", "collector_house", "collector_garage", "outdoor",
)
BINARY_ROLES = ("wood_active",)
ACTOR_ROLES = (
    "oil_enable", "wood_pump", "house_solar_pump", "garage_solar_pump",
    "garage_load_pump", "garage_unload_pump", "layer_pump",
    "heating_pump_1", "heating_pump_2", "heating_pump_3", "dhw_pump",
)
POWER_ROLES = ("grid_import", "grid_export")
DEFAULTS = {
    "solar_house_on": 3.0, "solar_house_off": 2.0,
    "solar_house_start_s": 60, "solar_house_stop_s": 60,
    "solar_garage_on": 3.0, "solar_garage_off": 2.0,
    "solar_garage_start_s": 60, "solar_garage_stop_s": 60,
    "load_min": 55.0, "load_pause": 52.0, "load_delay_s": 600,
    "cellar_warning": 75.0, "garage_warning": 85.0,
    "stale_s": 180, "startup_s": 60,
    "garage_volume": 861.0, "energy_reference": 45.0,
}
