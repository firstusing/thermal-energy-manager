"""Select actual local entities; no installation-specific IDs in the code."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import DOMAIN, TEMPERATURE_ROLES, BINARY_ROLES, ACTOR_ROLES, POWER_ROLES, DEFAULTS


def entity_select(domain, device_class=None):
    config = {"domain": domain}
    if device_class:
        config["device_class"] = device_class
    return selector.EntitySelector(selector.EntitySelectorConfig(**config))


def schema(values=None):
    values = values or {}
    fields = {}
    for roles, domain, dc in (
        (TEMPERATURE_ROLES, "sensor", "temperature"),
        (BINARY_ROLES, "binary_sensor", None),
        (ACTOR_ROLES, "switch", None),
        (POWER_ROLES, "sensor", "power"),
    ):
        for key in roles:
            marker = vol.Optional(key, description={"suggested_value": values[key]}) if values.get(key) else vol.Optional(key)
            fields[marker] = entity_select(domain, dc)
    for key, default in DEFAULTS.items():
        low, high = (0, 3600) if key.endswith("_s") else (0, 120)
        if key == "stale_s":
            low, high = 30, 86400
        elif key == "garage_volume":
            low, high = 1, 100000
        elif key == "energy_reference":
            low, high = 0, 90
        elif "_on" in key or "_off" in key:
            high = 30
        fields[vol.Required(key, default=values.get(key, default))] = selector.NumberSelector(
            selector.NumberSelectorConfig(min=low, max=high, step=1 if key.endswith("_s") else 0.1, mode="box")
        )
    return vol.Schema(fields)


def errors_for(values):
    errors = {}
    for solar in ("solar_house", "solar_garage"):
        if values[f"{solar}_on"] <= values[f"{solar}_off"]:
            errors[f"{solar}_on"] = "hysteresis"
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
            errors = errors_for(user_input)
            if not errors:
                return self.async_create_entry(title="Thermal Energy Manager", data=user_input)
        return self.async_show_form(step_id="user", data_schema=schema(user_input), errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return ThermalOptionsFlow()


class ThermalOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            errors = errors_for(user_input)
            if not errors:
                return self.async_create_entry(title="", data=user_input)
        values = user_input if user_input is not None else (self.config_entry.options or self.config_entry.data)
        return self.async_show_form(step_id="init", data_schema=schema(values), errors=errors)
