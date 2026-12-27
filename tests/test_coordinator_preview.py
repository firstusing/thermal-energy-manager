"""Simulate HA state reads and service calls; no actual HA or devices."""
import importlib
import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, AsyncMock

UTC = datetime(2026, 12, 21, 19, 5, tzinfo=timezone.utc)

class MockCoordinator:
    def __init__(self, hass, *args, **kwargs):
        self.hass = hass
        self.last_update_success = True

class MockStore:
    def __init__(self, *args, **kwargs):
        pass
    def async_delay_save(self, *args):
        pass

def stub(**kwargs):
    return types.SimpleNamespace(**kwargs)

modules = {
    "homeassistant": stub(),
    "homeassistant.helpers": stub(),
    "homeassistant.helpers.update_coordinator": stub(DataUpdateCoordinator=MockCoordinator),
    "homeassistant.helpers.storage": stub(Store=MockStore),
    "homeassistant.util": stub(dt=stub(utcnow=lambda: UTC)),
}
with patch.dict(sys.modules, modules):
    from custom_components.thermal_energy_manager.coordinator import ThermalCoordinator

def reported(raw, unit, age):
    return stub(state=str(raw), attributes={"unit_of_measurement": unit},
                last_reported=UTC-timedelta(seconds=age), last_updated=UTC-timedelta(seconds=age))

class CoordinatorPreview(unittest.IsolatedAsyncioTestCase):
    def make_coordinator(self, strict=False, enabled=False):
        states = {
            "cellar_upper":reported(65.0,"°C",800),
            "cellar_lower":reported(62.7,"°C",2),
            "collector_house":reported(2.0,"°C",600),
            "collector_garage":reported(6.5,"°C",2),
            "garage_upper":reported(70.0,"°C",700),
            "garage_middle":reported(62.0,"°C",700),
            "garage_lower":reported(55.0,"°C",700),
            "grid_import":reported("unavailable","W",2),
            "grid_export":reported("unknown","W",2),
            "wood_active":reported("on",None,10),
            "wood_pump":reported("on",None,5),
            "heat_pump_electric":reported(900,"W",2),
            "heat_pump_thermal":reported(2000,"W",2),
            "heat_pump_running":reported("on",None,2),
            "heat_pump_enable":reported("off",None,2),
        }
        cfg={k:k for k in states}
        cfg.update(startup_s=0,temperature_strict_age=strict,heat_pump_enabled=enabled)
        return ThermalCoordinator(stub(states=states),stub(data=cfg,options={},entry_id="test"))

    async def test_reported_problem(self):
        c=self.make_coordinator()
        d=await c._async_update_data()
        self.assertEqual(d["values"]["cellar_upper"],65.0)
        self.assertEqual(d["values"]["garage_lower"],55.0)
        self.assertEqual(len(d["age_warnings"]),5)
        self.assertEqual(set(d["invalid"]),{"grid_import","grid_export"})
        self.assertIsNotNone(d["garage_energy"])
        self.assertEqual(d["solar_house_delta"],-60.7)
        self.assertTrue(d["decisions"]["solar_house"]["age_unconfirmed"])
        self.assertTrue(d["decisions"]["garage_release"]["age_unconfirmed"])
        self.assertIsNone(d["grid_surplus"])
        self.assertFalse(d["heat_pump"]["enabled"])
        self.assertIsNone(d["heat_pump"]["electric_w"])
        self.assertIsNone(d["heat_pump"]["cop"])

    async def test_strict_separates_display_and_model(self):
        d=await self.make_coordinator(strict=True)._async_update_data()
        self.assertEqual(d["values"]["cellar_upper"],65.0)
        self.assertIsNone(d["solar_house_delta"])
        self.assertIsNone(d["garage_energy"])
        self.assertIsNone(d["garage_release"])
        self.assertEqual(len(d["age_warnings"]),5)

    async def test_heat_pump_read_only(self):
        c=self.make_coordinator(enabled=True)
        d=await c._async_update_data()
        hp=d["heat_pump"]
        self.assertTrue(hp["enabled"])
        self.assertTrue(hp["running"])
        self.assertFalse(hp["enable"])
        self.assertEqual(hp["cop"],2.22)
        self.assertEqual(hp["nominal_electric_w"],900.0)
        c.hass.states["heat_pump_running"]=reported("off",None,2)
        d=await c._async_update_data()
        self.assertIsNone(d["heat_pump"]["cop"])

    async def test_bad_temperature_does_not_get_used(self):
        c=self.make_coordinator()
        c.hass.states["cellar_upper"]=reported(893.8,"°C",800)
        d=await c._async_update_data()
        self.assertIn("cellar_upper",d["invalid"])
        self.assertNotIn("cellar_upper",d["age_warnings"])
        self.assertIsNone(d["values"]["cellar_upper"])
        self.assertIsNone(d["garage_release"])

    async def test_signed_mode_ignores_old_sensors_and_preserves_unknown(self):
        c=self.make_coordinator()
        c.config.update(grid_meter_mode="signed",grid_signed="sensor.ct",grid_positive_direction="unconfirmed")
        c.hass.states["sensor.ct"]=reported("-1.2","kW",3)
        d=await c._async_update_data()
        self.assertFalse(d["invalid"])
        self.assertEqual(d["values"]["grid_signed"],-1200)
        self.assertIsNone(d["grid_surplus"])
        c.config["grid_positive_direction"]="import"
        d=await c._async_update_data()
        self.assertEqual(d["grid_surplus"],1200)
        self.assertEqual(d["grid_import_power"],0)
        self.assertEqual(d["grid_export_power"],1200)
        c.hass.states["sensor.ct"]=reported("-1.2","kW",181)
        d=await c._async_update_data()
        self.assertIsNone(d["grid_surplus"])
        self.assertEqual(d["invalid"],["grid_signed"])

    async def test_actual_live_switch_and_return_to_simulation(self):
        c=self.make_coordinator()
        # Fictional fixture settings; not actual plant parameters.
        c.config.update(operation_mode="live",live_house_enabled=True,live_house_confirmed=True,
                        live_house_permit="binary_sensor.local_permit",house_solar_pump="switch.test_solar",
                        live_house_store_max=80,live_house_collector_min=5,live_house_collector_max=95,
                        solar_house_start_s=0,solar_house_stop_s=0)
        c.entry.data.update(c.config)
        c.hass.states["binary_sensor.local_permit"]=reported("on",None,0)
        c.hass.states["switch.test_solar"]=reported("off",None,0)
        c.hass.states["cellar_upper"]=reported("60","°C",0)
        c.hass.states["collector_house"]=reported("75","°C",0)
        calls=[]
        async def service(domain, action, data, blocking):
            calls.append((domain,action,data,blocking))
            c.hass.states["switch.test_solar"]=reported("on" if action=="turn_on" else "off",None,0)
        c.hass.services=stub(async_call=AsyncMock(side_effect=service))
        d=await c._async_update_data()
        self.assertEqual(calls,[("switch","turn_on",{"entity_id":"switch.test_solar"},True)])
        self.assertEqual(d["live"]["mode"],"live")
        await c._async_update_data()
        self.assertEqual(len(calls),1)
        c.entry.data["operation_mode"]="read_only"
        c.hass.states["collector_house"]=reported("60","°C",0)
        d=await c._async_update_data()
        self.assertEqual(d["live"]["mode"],"read_only")
        self.assertEqual(len(calls),1)

    async def test_live_unconfirmed_never_switches(self):
        c=self.make_coordinator()
        c.config.update(operation_mode="live",live_house_enabled=True)
        c.entry.data.update(c.config)
        c.hass.services=stub(async_call=AsyncMock())
        d=await c._async_update_data()
        self.assertIn("nicht bestätigt",d["live"]["modules"]["house"]["status"])
        c.hass.services.async_call.assert_not_awaited()

if __name__=="__main__":
    unittest.main()
