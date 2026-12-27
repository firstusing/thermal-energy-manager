"""Solid fuel pump: timing, live gates, adoption of the local fallback, retries. Fictional entities."""
import unittest
from unittest.mock import AsyncMock, patch
from custom_components.thermal_energy_manager.const import DEFAULTS
from custom_components.thermal_energy_manager.wood import WoodPump
import test_coordinator_preview as preview
from test_coordinator_preview import reported, stub


LIVE = {**DEFAULTS, "operation_mode": "live", "live_wood_pump_enabled": True, "live_wood_pump_confirmed": True,
        "wood_pump": "switch.test_wood", "wood_active": "binary_sensor.test_contact"}


class WoodModelTests(unittest.TestCase):
    def setUp(self):
        self.w = WoodPump()

    def step(self, now, contact, pump, cfg=LIVE):
        state, _, detail, _ = self.w.evaluate(cfg, now, contact, pump)
        return self.w.plan(cfg, now, state, pump, detail)[1]

    def test_start_after_60_s(self):
        self.assertIsNone(self.step(0, True, False))
        self.assertIsNone(self.step(59, True, False))
        self.assertIs(self.step(60, True, False), True)

    def test_contact_drop_restarts_start_delay(self):
        self.step(0, True, False)
        self.step(50, False, False)
        self.assertIsNone(self.step(60, True, False))
        self.assertIsNone(self.step(119, True, False))
        self.assertIs(self.step(120, True, False), True)

    def test_no_cycling_when_contact_drops(self):
        self.step(0, True, True)
        self.assertIsNone(self.step(20, False, True))
        self.assertIsNone(self.step(599, False, True))
        self.assertIs(self.step(600, False, True), False)

    def test_stop_delay_is_continuous(self):
        self.step(0, True, True)
        self.step(1000, False, True)
        self.step(1200, True, True)
        self.step(1210, False, True)
        self.assertIsNone(self.step(1509, False, True))
        self.assertIs(self.step(1510, False, True), False)

    def test_unknown_contact_never_stops(self):
        self.step(0, False, True)
        self.assertIsNone(self.step(5000, None, True))
        self.assertIsNone(self.step(5010, False, True))
        self.assertIsNone(self.step(5309, False, True))
        self.assertIs(self.step(5310, False, True), False)

    def test_unknown_pump_no_command(self):
        self.step(0, True, None)
        self.assertIsNone(self.step(500, True, None))

    def test_restart_keeps_running_pump(self):
        self.assertIsNone(self.step(0, False, True))
        self.assertIsNone(self.step(599, False, True))

    def test_local_fallback_is_adopted(self):
        self.step(0, True, False)
        self.assertIsNone(self.step(30, True, True))
        self.assertIsNone(self.w.fault)
        self.step(40, False, True)
        self.assertIs(self.step(630, False, True), False)

    def test_missing_feedback_retries_without_lock(self):
        self.step(0, True, False)
        now = 60
        for _ in range(5):
            self.assertIs(self.step(now, True, False), True)
            self.w.sent(True, now)
            self.assertIsNone(self.step(now+10, True, False))
            now += 20
        self.assertIsNotNone(self.w.fault)
        self.assertIsNone(self.step(now, True, True))
        self.assertIsNone(self.w.fault)

    def test_gates(self):
        for change in ({"operation_mode": "read_only"}, {"live_wood_pump_enabled": False},
                       {"live_wood_pump_confirmed": False}, {"wood_pump": None},
                       {"layer_pump": "switch.test_wood"}, {"wood_active": None}):
            self.w = WoodPump()
            cfg = {**LIVE, **change}
            self.step(0, True, False, cfg)
            self.assertIsNone(self.step(500, True, False, cfg), change)

    def test_start_delay_stays_below_local_fallback(self):
        cfg = {**LIVE, "wood_start_s": 3600}
        self.step(0, True, False, cfg)
        self.assertIs(self.step(120, True, False, cfg), True)


class WoodCoordinatorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.now = 1000.0
        clock = patch.dict(preview.ThermalCoordinator._async_update_data.__globals__, monotonic=lambda: self.now)
        clock.start()
        self.addCleanup(clock.stop)
        c = self.c = preview.CoordinatorPreview().make_coordinator()
        c.config.update({k: v for k, v in LIVE.items() if "wood" in k or k == "operation_mode"})
        c.entry.data.update(c.config)
        # Both reports are hours old: the contact only reports changes.
        c.hass.states["binary_sensor.test_contact"] = reported("on", None, 9000)
        c.hass.states["switch.test_wood"] = reported("off", None, 9000)
        self.calls = []
        async def service(domain, action, data, blocking):
            self.calls.append((domain, action, data["entity_id"]))
            c.hass.states["switch.test_wood"] = reported("on" if action == "turn_on" else "off", None, 0)
        c.hass.services = stub(async_call=AsyncMock(side_effect=service))

    async def at(self, seconds):
        self.now = 1000.0+seconds
        return await self.c._async_update_data()

    async def test_full_cycle(self):
        d = await self.at(0)
        self.assertEqual(self.calls, [])
        self.assertNotIn("wood_pump_unconfirmed", d["warnings"])
        await self.at(60)
        self.assertEqual(self.calls, [("switch", "turn_on", "switch.test_wood")])
        self.c.hass.states["binary_sensor.test_contact"] = reported("off", None, 0)
        await self.at(70)
        await self.at(660)
        self.assertEqual(len(self.calls), 1)
        await self.at(680)
        self.assertEqual(self.calls[-1], ("switch", "turn_off", "switch.test_wood"))
        self.assertEqual(len(self.calls), 2)

    async def test_simulation_shows_model_but_never_switches(self):
        self.c.entry.data["operation_mode"] = self.c.config["operation_mode"] = "read_only"
        await self.at(0)
        d = await self.at(60)
        self.assertEqual(self.calls, [])
        self.assertIs(d["strategy"]["decisions"]["wood_pump"]["state"], True)
        self.assertIn("wood_pump_unconfirmed", d["warnings"])

    async def test_service_error_is_retried(self):
        self.c.hass.services.async_call.side_effect = RuntimeError("test")
        await self.at(0)
        with self.assertLogs(level="ERROR"):
            d = await self.at(60)
            self.assertIn("wiederholt", d["live"]["modules"]["wood_pump"]["status"])
            await self.at(80)
        self.assertEqual(self.c.hass.services.async_call.await_count, 2)

    async def test_journal_error_does_not_block(self):
        self.c.journal_error = "test"
        await self.at(0)
        await self.at(60)
        self.assertEqual(len(self.calls), 1)


if __name__ == "__main__":
    unittest.main()
