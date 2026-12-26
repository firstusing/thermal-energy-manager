"""Admin-only frontend, read-only snapshot API and bounded virtual-test session API."""
from pathlib import Path
import voluptuous as vol

from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback

from .const import DOMAIN, PANEL_PATH, VERSION, ROLE_LABELS, TEMPERATURE_ROLES, ACTOR_ROLES, BINARY_ROLES, POWER_ROLES

STATIC_URL = "/api/thermal_energy_manager/static"


async def async_setup_panel_resources(hass):
    await hass.http.async_register_static_paths([
        StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), False)
    ])
    websocket_api.async_register_command(hass, websocket_snapshot)
    websocket_api.async_register_command(hass, websocket_execution_test)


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
        "execution": coordinator.execution_snapshot(),
        "settings": coordinator.config,
        "labels": ROLE_LABELS,
        "roles": {"temperature": TEMPERATURE_ROLES, "actor": ACTOR_ROLES,
                  "binary": BINARY_ROLES, "power": POWER_ROLES},
        "events": coordinator.journal.recent(200),
        "event_count": len(coordinator.journal.events),
        "journal_error": coordinator.journal_error,
    })

@websocket_api.require_admin
@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/execution_test",
    vol.Required("action"): vol.In(("start", "stop")),
    vol.Optional("confirmed", default=False): bool,
})
@callback
def websocket_execution_test(hass, connection, msg):
    coordinator = next(iter(hass.data.get(DOMAIN, {}).values()), None)
    if coordinator is None:
        connection.send_error(msg["id"], "not_found", "TEM-Integration ist noch nicht eingerichtet.")
        return
    try:
        # The only direct command is start/stop of a bounded virtual test session.
        if msg["action"] == "start":
            coordinator.start_execution_test(msg["confirmed"])
        else:
            coordinator.stop_execution_test()
    except ValueError as err:
        connection.send_error(msg["id"], "not_allowed", str(err))
        return
    connection.send_result(msg["id"], coordinator.execution_snapshot())
