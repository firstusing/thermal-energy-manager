"""Admin-only frontend and read-only snapshot API."""
from pathlib import Path
import voluptuous as vol

from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback

from .const import DOMAIN, PANEL_PATH, VERSION, ROLE_LABELS, TEMPERATURE_ROLES, ACTOR_ROLES, BINARY_ROLES, POWER_ROLES, DEMAND_ROLES, TARGET_ROLES, SCHEDULE_ROLES

STATIC_URL = "/api/thermal_energy_manager/static"


async def async_setup_panel_resources(hass):
    await hass.http.async_register_static_paths([
        StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), False)
    ])
    websocket_api.async_register_command(hass, websocket_snapshot)


async def async_add_panel(hass):
    await panel_custom.async_register_panel(
        hass,
        webcomponent_name="tem-energy-panel",
        frontend_url_path=PANEL_PATH,
        module_url=f"{STATIC_URL}/panel.js?v={VERSION}",
        sidebar_title="Thermal Energy Manager",
        sidebar_icon="mdi:heat-wave",
        require_admin=True,
        config={},
    )


def async_remove_panel(hass):
    frontend.async_remove_panel(hass, PANEL_PATH)


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/snapshot"})
@callback
def websocket_snapshot(hass, connection, msg):
    coordinators = hass.data.get(DOMAIN, {})
    coordinator = next(iter(coordinators.values()), None)
    if coordinator is None or coordinator.data is None:
        connection.send_error(msg["id"], "not_found", "TEM-Integration ist noch nicht eingerichtet.")
        return
    connection.send_result(msg["id"], {
        "version": VERSION,
        "data": coordinator.data,
        "coordinator_ok": coordinator.last_update_success,
        "settings": coordinator.config,
        "labels": ROLE_LABELS,
        "roles": {"temperature": (*TEMPERATURE_ROLES,*TARGET_ROLES), "actor": ACTOR_ROLES,
                  "binary": (*BINARY_ROLES,*DEMAND_ROLES,*SCHEDULE_ROLES), "power": POWER_ROLES},
        "events": coordinator.journal.recent(200),
        "trial": coordinator.trial.data() if coordinator.config["plant_control_enabled"] else None,
        "event_count": len(coordinator.journal.events),
        "journal_error": coordinator.journal_error,
    })

