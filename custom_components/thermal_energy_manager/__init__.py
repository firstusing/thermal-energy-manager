"""Thermal Energy Manager: simulation and conditional live operation."""
import logging
from .const import DOMAIN, TRANSFER_PUMPS

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass, config):
    from .panel import async_setup_panel_resources
    await async_setup_panel_resources(hass)
    return True


async def async_setup_entry(hass, entry):
    from .coordinator import ThermalCoordinator
    from .panel import async_add_panel
    coordinator = ThermalCoordinator(hass, entry)
    await coordinator.async_load_journal()
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])
    try:
        await async_add_panel(hass)
    except Exception:
        # Keep the existing sensors working even if a frontend API changes.
        _LOGGER.exception("TEM-Seitenleiste konnte nicht registriert werden")
    entry.async_on_unload(entry.add_update_listener(_reload))
    _watch_transfer_pumps(hass, entry, coordinator)
    return True


def _watch_transfer_pumps(hass, entry, coordinator):
    """React at once to the pumps, the solid fuel contact and the former automation, not at the next 10 s cycle."""
    from homeassistant.core import callback
    from homeassistant.helpers.event import async_track_state_change_event
    entities = [entity for a in (*TRANSFER_PUMPS, "wood_active", "legacy_controller") if (entity := coordinator.config.get(a))]
    if not entities:
        return

    @callback
    def changed(event):
        old, new = event.data.get("old_state"), event.data.get("new_state")
        if new and (old is None or old.state != new.state):
            hass.async_create_task(coordinator.async_request_refresh())

    entry.async_on_unload(async_track_state_change_event(hass, entities, changed))


async def _reload(hass, entry):
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if coordinator:
        coordinator.stopping = True
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    from .panel import async_remove_panel
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if coordinator:
        coordinator.stopping = True
    unloaded = await hass.config_entries.async_unload_platforms(entry, ["sensor"])
    if unloaded:
        coordinator = hass.data[DOMAIN].pop(entry.entry_id, None)
        if coordinator:
            await coordinator.async_flush_journal()
        try:
            async_remove_panel(hass)
        except Exception:
            _LOGGER.debug("TEM-Seitenleiste war nicht registriert", exc_info=True)
    return unloaded
