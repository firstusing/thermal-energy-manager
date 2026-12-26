"""Simulate HA state reads; no actual Home Assistant install or device commands."""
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

    async def test_actual_virtual_service_only_after_arm(self):
        from custom_components.thermal_energy_manager.const import TEST_HELPER
        c=self.make_coordinator()
        c.config.update(operation_mode="execution_test",execution_model="solar_garage")
        # Fresh temperature allows a valid false solar model.
        c.hass.states["garage_lower"]=reported("60","°C",0)
        c.hass.states[TEST_HELPER]=reported("on",None,0)
        calls=[]
        async def service(domain, action, data, blocking):
            calls.append((domain,action,data,blocking))
            c.hass.states[TEST_HELPER]=reported("off",None,0)
        c.hass.services=stub(async_call=AsyncMock(side_effect=service))
        await c._async_update_data()
        self.assertFalse(calls)
        c.start_execution_test(True)
        d=await c._async_update_data()
        self.assertEqual(calls,[("input_boolean","turn_off",{"entity_id":TEST_HELPER},True)])
        self.assertEqual(d["execution"]["helper_state"],"off")
        self.assertEqual(d["execution"]["last_command"],"AUS")
        await c._async_update_data()
        self.assertEqual(len(calls),1)
        c.stop_execution_test()
        c.hass.states[TEST_HELPER]=reported("on",None,0)
        await c._async_update_data()
        self.assertEqual(len(calls),1)

    async def test_test_failure_disarms(self):
        from custom_components.thermal_energy_manager.const import TEST_HELPER
        c=self.make_coordinator()
        c.config.update(operation_mode="execution_test",execution_model="solar_garage")
        c.hass.states["garage_lower"]=reported("60","°C",0)
        c.hass.states[TEST_HELPER]=reported("on",None,0)
        c.hass.services=stub(async_call=AsyncMock(side_effect=RuntimeError("test failure")))
        c.start_execution_test(True)
        with self.assertLogs("custom_components.thermal_energy_manager.coordinator",level="ERROR"):
            d=await c._async_update_data()
        self.assertFalse(d["execution"]["armed"])
        self.assertEqual(c.hass.services.async_call.await_count,1)
        d=await c._async_update_data()
        self.assertEqual(c.hass.services.async_call.await_count,1)

if __name__=="__main__":
    unittest.main()
