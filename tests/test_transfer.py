"""Both transfer pumps always run as a pair. Fictional values and entities only."""
import unittest
from unittest.mock import AsyncMock, patch
from custom_components.thermal_energy_manager.const import DEFAULTS, TRANSFER_PUMPS
from custom_components.thermal_energy_manager.live import CirculationLive
from custom_components.thermal_energy_manager.transfer import TransferPair
from tests.test_coordinator_preview import ThermalCoordinator, reported, stub

LOAD, UNLOAD = TRANSFER_PUMPS
ZONES = dict(cellar_upper=60, cellar_lower=62, garage_upper=45, garage_middle=40, garage_lower=35)


def config():
    cfg = dict(DEFAULTS, operation_mode="live", live_house_store_max=80, live_garage_store_max=90)
    for a in TRANSFER_PUMPS:
        cfg.update({a: "switch.test_"+a, f"live_{a}_enabled": True, f"live_{a}_confirmed": True,
                    f"live_{a}_permit": "binary_sensor.test_"+a})
    return cfg


class PairTests(unittest.TestCase):
    def setUp(self):
        self.cfg = config()
        self.values = dict(ZONES, wood_active=True, oil_enable=False, **{LOAD: False, UNLOAD: False})
        self.readings = {k: {"age_s": 0} for k in self.values}
        self.permits = {a: (True, 0) for a in TRANSFER_PUMPS}
        self.rooms = {1: True, 2: True, 3: True}
        self.pair = TransferPair()

    def plan(self, now, load=False, unload=False, initializing=False):
        return self.pair.plan(self.cfg, now, initializing, self.values, self.readings, self.permits,
                              {LOAD: {"state": load}, UNLOAD: {"state": unload}}, self.rooms)

    def report(self, load, unload):
        self.values.update({LOAD: load, UNLOAD: unload})

    def test_either_direction_starts_and_stops_both(self):
        self.assertIs(self.plan(0, unload=True)[1], True)
        self.pair.sent(True, 0)
        self.report(True, False)
        self.assertIsNone(self.plan(5, unload=True)[1])
        self.report(True, True)
        self.assertIsNone(self.plan(10, unload=True)[1])
        self.assertIsNone(self.plan(20, load=True)[1])
        self.assertIs(self.plan(30)[1], False)
        self.assertIsNone(self.pair.fault)

    def test_loading_keeps_continuous_interval(self):
        self.assertIsNone(self.plan(0, load=True)[1])
        self.values["cellar_upper"] = 54
        self.assertIsNone(self.plan(599, load=True)[1])
        self.values["cellar_upper"] = 55
        self.assertIsNone(self.plan(600, load=True)[1])
        self.assertIsNone(self.plan(1199, load=True)[1])
        self.assertIs(self.plan(1200, load=True)[1], True)

    def test_external_change_of_either_pump_is_followed(self):
        for state in ((True, False), (False, True)):
            for before in (False, True):
                self.pair = TransferPair()
                self.report(before, before)
                self.plan(0, unload=before)
                self.report(*state)
                self.assertIs(self.plan(1, unload=before)[1], not before)

    def test_coupling_without_measurements_after_restart_and_when_locked(self):
        for zone in ZONES:
            self.values[zone] = None
        self.report(True, False)
        self.assertIs(self.plan(0, initializing=True)[1], True)
        self.pair.sent(True, 0)
        self.report(True, True)
        self.plan(1)
        self.report(True, False)
        self.assertIs(self.plan(2)[1], False)
        self.pair.sent(False, 2)
        self.report(False, False)
        self.plan(3)
        self.assertIsNotNone(self.pair.fault)
        self.report(False, True)
        self.assertIs(self.plan(4)[1], True)

    def test_missing_on_report_ends_with_both_off(self):
        self.assertIs(self.plan(0, unload=True)[1], True)
        self.pair.sent(True, 0)
        self.report(True, False)
        for now in (20, 40):
            self.assertIs(self.plan(now, unload=True)[1], True)
            self.pair.sent(True, now)
        self.assertIs(self.plan(60, unload=True)[1], False)
        self.pair.sent(False, 60)
        self.assertIs(self.plan(80)[1], False)
        self.report(False, False)
        self.pair.sent(False, 80)
        self.plan(81)
        self.assertIsNone(self.plan(90, unload=True)[1])
        self.assertIsNotNone(self.pair.fault)

    def test_unknown_pump_or_demand_never_switches(self):
        self.report(True, None)
        self.assertIsNone(self.plan(0, unload=True)[1])
        self.report(True, True)
        self.assertIsNone(self.plan(1, load=None, unload=False)[1])

    def test_model_gates_and_local_permit(self):
        self.permits[LOAD] = (False, 0)
        self.assertIsNone(self.plan(0, unload=True)[1])
        self.report(False, True)
        self.assertIsNone(self.plan(1)[1])
        self.permits[LOAD] = (True, 0)
        self.report(False, False)
        for key, value in ((f"live_{LOAD}_enabled", False), (f"live_{UNLOAD}_confirmed", False),
                           (LOAD, self.cfg[UNLOAD]), ("live_garage_store_max", 40), ("operation_mode", "read_only")):
            self.pair = TransferPair()
            with patch.dict(self.cfg, {key: value}):
                self.assertIsNone(self.plan(2, unload=True)[1], key)
        self.rooms[2] = False
        self.assertIsNone(self.plan(3, unload=True)[1])

    def test_single_pump_controller_never_handles_transfer(self):
        for a in TRANSFER_PUMPS:
            self.assertIsNone(CirculationLive(a).plan(self.cfg, 0, False, self.values, self.readings, True, 0,
                                                      {"state": True}, self.rooms)[1])


class CoordinatorPairTests(unittest.IsolatedAsyncioTestCase):
    def make(self, load, unload):
        cfg = dict(config(), startup_s=0, **{k: k for k in (*ZONES, "wood_active", "oil_enable")})
        states = {k: reported(v, "°C", 0) for k, v in ZONES.items()}
        states.update(wood_active=reported("on", None, 0), oil_enable=reported("off", None, 0))
        for a, v in ((LOAD, load), (UNLOAD, unload)):
            states[cfg[a]] = reported(v, None, 0)
            states[cfg[f"live_{a}_permit"]] = reported("on", None, 0)
        c = ThermalCoordinator(stub(states=states), stub(data=cfg, options={}, entry_id="test"))
        async def service(domain, action, data, blocking):
            for e in data["entity_id"]:
                states[e] = reported("on" if action == "turn_on" else "off", None, 0)
        c.hass.services = stub(async_call=AsyncMock(side_effect=service))
        return c, states, cfg

    async def test_one_call_for_both_and_status(self):
        both = {"entity_id": ["switch.test_"+a for a in TRANSFER_PUMPS]}
        for state in (("on", "off"), ("off", "on")):
            c, states, cfg = self.make(*state)
            d = await c._async_update_data()
            c.hass.services.async_call.assert_awaited_once_with("switch", "turn_on", both, blocking=True)
            self.assertEqual({states[e].state for e in both["entity_id"]}, {"on"})
            self.assertEqual(d["live"]["modules"][LOAD]["last_command"], "EIN")
            await c._async_update_data()
            states[cfg[LOAD]] = reported("off", None, 0)
            await c._async_update_data()
            self.assertEqual(c.hass.services.async_call.await_args.args[1], "turn_off")
            self.assertEqual({states[e].state for e in both["entity_id"]}, {"off"})

    async def test_simulation_never_switches(self):
        c, states, cfg = self.make("on", "off")
        c.config["operation_mode"] = "read_only"
        c.entry.data["operation_mode"] = "read_only"
        await c._async_update_data()
        c.hass.services.async_call.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
