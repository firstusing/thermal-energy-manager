"""Local config flow and grouped option forms; never writes to the plant."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import DOMAIN, TEMPERATURE_ROLES, BINARY_ROLES, ACTOR_ROLES, POWER_ROLES, DEFAULTS, HEAT_PUMP_ROLES, SELECT_OPTIONS, LIVE_PERMIT_ROLES, LIVE_LIMIT_KEYS, LIVE_CHANNELS, resolved_config, DEMAND_ROLES, CLIMATE_ROLES, TARGET_ROLES, NORMAL_LIVE_ACTORS, NORMAL_LIVE_PERMITS, WOOD_LABELS, PLANT_LABELS, SCHEDULE_ROLES
from .plant import missing_roles

GROUPS = {
    "storage": ("cellar_upper", "cellar_lower", "garage_upper", "garage_middle", "garage_lower",
                "garage_load_pump", "garage_unload_pump", "layer_pump", "load_min", "load_pause",
                "load_delay_s", "garage_volume", "energy_reference", "transfer_on", "transfer_off", "transfer_delay_s", "layer_on", "layer_off", "layer_delay_s", "dynamic_reserve_enabled", "transfer_monitor_delay_s"),
    "solar": ("collector_house", "collector_garage", "house_solar_pump", "garage_solar_pump",
              "solar_house_on", "solar_house_off", "solar_house_start_s", "solar_house_stop_s",
              "solar_garage_on", "solar_garage_off", "solar_garage_start_s", "solar_garage_stop_s", "solar_house_normal_max", "solar_garage_normal_max"),
    "sources": ("outdoor", "wood_active", "wood_pump", "oil_enable", "heating_storage_target", "oil_day_start_h", "oil_day_end_h", "oil_hysteresis", "wood_cycle_window_s"),
    "heat_pump": ("heat_pump_enabled", *HEAT_PUMP_ROLES, "heat_pump_nominal_electric", "heat_pump_nominal_thermal"),
    "circuits": ("heating_pump_1", "heating_pump_2", "heating_pump_3", "dhw_pump", *DEMAND_ROLES, *CLIMATE_ROLES, "comfort_day", "comfort_night"),
    "energy": ("grid_meter_mode", "grid_import", "grid_export", "grid_signed", "grid_positive_direction", "power_stale_s"),
    "operation": ("operation_mode",),
    "plant_control": (*PLANT_LABELS, "heating_storage_target"),
    "live_control": ("live_stale_s", *[f"live_{c}_{k}" for c in LIVE_CHANNELS for k in ("enabled", "confirmed", "permit", "store_max", "collector_min", "collector_max")]),
    "live_circulation": tuple(f"live_{a}_{k}" for a in NORMAL_LIVE_ACTORS for k in ("enabled","confirmed","permit")),
    "live_wood": tuple(WOOD_LABELS),
    "diagnostics": ("cellar_warning", "garage_warning", "stale_s", "temperature_strict_age", "startup_s"),
}


def schema(values=None, keys=None):
    values = values or {}
    fields = {}
    for roles, domain in ((TEMPERATURE_ROLES, "sensor"), ((*BINARY_ROLES, *LIVE_PERMIT_ROLES, *DEMAND_ROLES, *NORMAL_LIVE_PERMITS), "binary_sensor"),
                          (ACTOR_ROLES, "switch"), (POWER_ROLES, "sensor"), (TARGET_ROLES, "input_number"),
                          (SCHEDULE_ROLES, "schedule"), (("legacy_controller",), "automation")):
        for key in roles:
            if keys is not None and key not in keys:
                continue
            marker = vol.Optional(key, description={"suggested_value": values[key]}) if values.get(key) else vol.Optional(key)
            # Sensors lacking device_class (e.g. custom VBus sensors) remain selectable.
            fields[marker] = selector.EntitySelector(selector.EntitySelectorConfig(domain=domain))
    for key, domain in (*((k, "climate") for k in CLIMATE_ROLES), ("notify_targets", "notify")):
        if keys is not None and key not in keys:
            continue
        marker = vol.Optional(key, description={"suggested_value": values[key]}) if values.get(key) else vol.Optional(key)
        fields[marker] = selector.EntitySelector(selector.EntitySelectorConfig(domain=domain, multiple=True))
    for key in LIVE_LIMIT_KEYS:
        if keys is not None and key not in keys:
            continue
        marker = vol.Optional(key, description={"suggested_value": values[key]}) if values.get(key) is not None else vol.Optional(key)
        fields[marker] = selector.NumberSelector(selector.NumberSelectorConfig(min=-60, max=300, step=0.1, mode="box"))
    for key, default in DEFAULTS.items():
        if keys is not None and key not in keys:
            continue
        if key in SELECT_OPTIONS:
            fields[vol.Required(key, default=values.get(key, default))] = selector.SelectSelector(
                selector.SelectSelectorConfig(options=[
                    {"value": value, "label": label} for value, label in SELECT_OPTIONS[key].items()
                ])
            )
            continue
        if isinstance(default, bool):
            fields[vol.Required(key, default=values.get(key, default))] = selector.BooleanSelector()
            continue
        low, high = (0, 3600) if key.endswith("_s") else (0, 120)
        if key.endswith("_h"):
            low, high = 0, 23
        elif key == "wood_start_s":
            low, high = 0, 120
        elif key == "plant_stale_s":
            low, high = 600, 86400
        elif key == "disinfection_temp":
            low, high = 55, 80
        elif key == "live_stale_s":
            low, high = 15, 180
        elif key in ("stale_s", "power_stale_s"):
            low, high = 30, 86400
        elif key.startswith("heat_pump_nominal_"):
            low, high = 1, 100000
        elif key == "garage_volume":
            low, high = 1, 100000
        elif key == "energy_reference":
            low, high = 0, 90
        elif "_on" in key or "_off" in key:
            high = 30
        fields[vol.Required(key, default=values.get(key, default))] = selector.NumberSelector(
            selector.NumberSelectorConfig(min=low, max=high, step=1 if key.endswith(("_s","_h")) else 0.1, mode="box")
        )
    return vol.Schema(fields)


def errors_for(values):
    errors = {}
    if values.get("grid_meter_mode") == "signed":
        if not values.get("grid_signed"):
            errors["grid_signed"] = "ct_required"
        # "unconfirmed" is intentional: raw CT remains readable, no direction is inferred.
    if values.get("grid_meter_mode") == "separate" and values.get("grid_import") and values.get("grid_import") == values.get("grid_export"):
        errors["grid_export"] = "distinct_meter"
    for solar in ("solar_house", "solar_garage"):
        if values[f"{solar}_on"] <= values[f"{solar}_off"]:
            errors[f"{solar}_on"] = "hysteresis"
    for prefix in ("transfer", "layer"):
        if values[prefix+"_on"] <= values[prefix+"_off"]:
            errors[prefix+"_on"] = "hysteresis"
    if values["load_min"] <= values["load_pause"]:
        errors["load_min"] = "hysteresis"
    return errors


class ThermalConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        errors = {}
        if user_input is not None:
            errors = errors_for({**DEFAULTS, **user_input})
            if not errors:
                return self.async_create_entry(title="Thermal Energy Manager", data=user_input)
        return self.async_show_form(step_id="user", data_schema=schema(user_input), errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return ThermalOptionsFlow()


class ThermalOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        return self.async_show_menu(step_id="init", menu_options=list(GROUPS))

    async def _group(self, name, user_input):
        current = resolved_config(self.config_entry.options or self.config_entry.data)
        keys = GROUPS[name]
        errors = {}
        if user_input is not None:
            # Remove only optional entities cleared in this group; preserve all other mappings.
            candidate = {k: v for k, v in current.items() if k not in keys}
            candidate.update(user_input)
            errors = errors_for(candidate)
            if name == "plant_control" and candidate.get("plant_control_enabled") and missing_roles(candidate):
                errors["plant_control_enabled"] = "plant_roles"
            if not errors:
                return self.async_create_entry(title="", data=candidate)
            current = candidate
        return self.async_show_form(step_id=name, data_schema=schema(current, keys), errors=errors)

    async def async_step_storage(self, user_input=None):
        return await self._group("storage", user_input)

    async def async_step_solar(self, user_input=None):
        return await self._group("solar", user_input)

    async def async_step_sources(self, user_input=None):
        return await self._group("sources", user_input)

    async def async_step_heat_pump(self, user_input=None):
        return await self._group("heat_pump", user_input)

    async def async_step_circuits(self, user_input=None):
        return await self._group("circuits", user_input)

    async def async_step_energy(self, user_input=None):
        return await self._group("energy", user_input)

    async def async_step_operation(self, user_input=None):
        return await self._group("operation", user_input)

    async def async_step_plant_control(self, user_input=None):
        return await self._group("plant_control", user_input)

    async def async_step_live_control(self, user_input=None):
        return await self._group("live_control", user_input)

    async def async_step_live_circulation(self, user_input=None):
        return await self._group("live_circulation", user_input)

    async def async_step_live_wood(self, user_input=None):
        return await self._group("live_wood", user_input)

    async def async_step_diagnostics(self, user_input=None):
        return await self._group("diagnostics", user_input)
