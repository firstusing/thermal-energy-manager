"""Thermal Energy Manager: simulation and conditional live operation."""
import logging
from .const import DOMAIN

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
    return True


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
