"""Plant control against an independent copy of the former automation. Fictional entities only."""
from datetime import datetime, timezone
import itertools
import json
import unittest
from unittest.mock import AsyncMock
from custom_components.thermal_energy_manager.const import DEFAULTS
from custom_components.thermal_energy_manager.plant import ACTORS, GROUPS, PlantControl, TEMPERATURES, missing_roles
from custom_components.thermal_energy_manager.trial import Trial
from tests.test_coordinator_preview import ThermalCoordinator, reported, stub

BASE = dict(cellar_upper=50, cellar_lower=48, garage_upper=45, garage_lower=40, collector_house=10, collector_garage=10)
AGES = {k: 0 for k in TEMPERATURES}


def automation(v, on):
    """The Home Assistant automation as it ran on the plant (pair version); `on` = current states."""
    s = dict(on)
    wood, leg = v["wood_active"], v["disinfection_schedule"]
    ku, ko, go, gu = v["cellar_lower"], v["cellar_upper"], v["garage_upper"], v["garage_lower"]
    pair = wood or ((leg and (ku < 70 or ko < 70)) or go > ko+3 or (go >= ko+2 and s["transfer"]))
    s["transfer"] = pair
    if wood:
        s["oil"] = False
    elif leg:
        s["oil"] = ku < 70 or ko < 70
    elif not v["oil_schedule"] or ko >= v["heating_storage_target"]:
        s["oil"] = False
    elif ku < 55:
        s["oil"] = True
    if v["collector_garage"] > gu+3:
        s["solar_garage"] = True
    elif v["collector_garage"] < gu+2:
        s["solar_garage"] = False
    if v["collector_house"] > ku+3 and ko < 75:
        s["solar_house"] = True
    elif ko >= 75 or v["collector_house"] < ku+2:
        s["solar_house"] = False
    return s


class PlantRules(unittest.TestCase):
    def setUp(self):
        self.cfg = dict(DEFAULTS, oil_schedule="schedule.oil")
        self.values = dict(BASE, wood_active=False, oil_schedule=True, disinfection_schedule=False,
                           heating_storage_target=53, **{a: False for a in ACTORS})
        self.plant = PlantControl()

    def run_plant(self, now=0, ages=AGES):
        return {g: r["state"] for g, r in self.plant.evaluate(self.cfg, now, 12, self.values, ages).items()}

    def settled(self):
        self.run_plant(0)
        return self.run_plant(60)

    def test_same_result_as_automation(self):
        count = 0
        for wood, leg, oil, ko, ku, go, gu, roof, on in itertools.product(
                (True, False), (True, False), (True, False), (50, 53, 70, 75), (48, 55, 70), (51, 52.5, 55.5, 77.5),
                (40, 49.5), (45, 50.5, 60, 80), (True, False)):
            self.values.update(wood_active=wood, disinfection_schedule=leg, oil_schedule=oil, cellar_upper=ko, cellar_lower=ku,
                               garage_upper=go, garage_lower=gu, collector_house=roof, collector_garage=roof, **{a: on for a in ACTORS})
            self.plant = PlantControl()
            self.assertEqual(self.settled(), automation(self.values, {g: on for g in GROUPS}), self.values)
            count += 1
        self.assertGreater(count, 3000)

    def test_missing_values(self):
        for k in TEMPERATURES:
            self.values[k] = None
        for on in (True, False):
            self.values.update({a: on for a in ACTORS})
            self.plant = PlantControl()
            self.assertEqual(self.settled(), {"oil": False, "transfer": False, "solar_house": on, "solar_garage": on})
        self.values["wood_active"] = True
        self.assertIs(self.settled()["transfer"], True)
        self.values.update(wood_active=None, garage_load_pump=True, garage_unload_pump=True, oil_enable=True)
        result = self.settled()
        self.assertIs(result["transfer"], True)
        self.assertIs(result["oil"], False)

    def test_old_reading_is_missing_only_after_limit(self):
        self.assertIs(self.run_plant(ages={**AGES, "cellar_upper": 3600})["oil"], True)
        self.assertIs(self.run_plant(ages={**AGES, "cellar_upper": 21601})["oil"], False)
        self.assertIs(self.run_plant(ages={**AGES, "cellar_upper": None})["oil"], False)

    def test_delay_and_immediate_wood(self):
        self.values["garage_upper"] = 60
        self.assertIs(self.run_plant(0)["transfer"], False)
        self.assertIs(self.run_plant(59)["transfer"], False)
        self.assertIs(self.run_plant(60)["transfer"], True)
        self.values["garage_upper"] = 45
        self.run_plant(61)
        self.values["wood_active"] = True
        self.assertIs(self.run_plant(62)["transfer"], True)

    def test_single_pump_is_followed_and_unknown_state_blocks(self):
        self.values.update(wood_active=True, garage_load_pump=True)
        group = self.plant.groups["transfer"]
        target = self.run_plant()["transfer"]
        self.assertIs(group.command(target, [True, False], 0)[1], True)
        self.values["garage_unload_pump"] = None
        self.assertIsNone(self.run_plant()["transfer"])
        self.assertIsNone(group.command(None, [True, None], 0)[1])

    def test_command_repeats_and_never_latches(self):
        group = self.plant.groups["oil"]
        now = 0
        for wait in (20, 20, 60, 60):
            self.assertIs(group.command(True, [False], now)[1], True)
            group.sent(True, now)
            self.assertIsNone(group.command(True, [False], now+wait-1)[1])
            now += wait
        self.assertIsNotNone(group.fault)
        self.assertIs(group.command(False, [True], now)[1], False)
        self.assertIsNone(group.command(True, [True], now)[1])
        self.assertIsNone(group.fault)

    def test_disinfection_message_once_per_window(self):
        self.values.update(disinfection_schedule=True, oil_enable=True, cellar_upper=70, cellar_lower=69)
        done = lambda: self.plant.disinfection_done(self.cfg, self.values, AGES)
        self.assertFalse(done())
        self.values["cellar_lower"] = 70
        self.assertTrue(done())
        self.assertFalse(done())
        self.values["disinfection_schedule"] = False
        self.run_plant()
        self.values["disinfection_schedule"] = True
        self.assertTrue(done())

    def test_fallbacks_for_schedule_and_target(self):
        self.cfg.pop("oil_schedule")
        self.assertIs(self.run_plant()["oil"], True)
        self.assertIs(self.plant.evaluate(self.cfg, 0, 23, self.values, AGES)["oil"]["state"], False)
        self.values.update(cellar_upper=58, heating_storage_target=None)
        self.assertIs(self.run_plant()["oil"], True)


class PlantCoordinator(unittest.IsolatedAsyncioTestCase):
    def make(self, mode="live", legacy="off", **extra):
        cfg = {a: "switch."+a for a in (*ACTORS, "wood_pump")}
        cfg.update({k: "sensor."+k for k in TEMPERATURES})
        cfg.update(wood_active="binary_sensor.wood", legacy_controller="automation.old", oil_schedule="schedule.oil",
                   disinfection_schedule="schedule.hot", heating_storage_target="input_number.target", notify_targets=["notify.phone"],
                   operation_mode=mode, startup_s=0, plant_control_enabled=True, live_wood_pump_enabled=True, live_wood_pump_confirmed=True)
        cfg.update(extra)
        st = {"sensor."+k: reported(v, "°C", 600) for k, v in BASE.items()}
        st.update({"switch."+a: reported("off", None, 600) for a in (*ACTORS, "wood_pump")})
        st.update({"binary_sensor.wood": reported("off", None, 0), "automation.old": reported(legacy, None, 0),
                   "schedule.oil": reported("on", None, 0), "schedule.hot": reported("off", None, 0),
                   "input_number.target": reported(53, "°C", 9000)})
        c = ThermalCoordinator(stub(states=st), stub(data=cfg, options={}, entry_id="test"))
        async def service(domain, action, data, blocking):
            if domain == "switch":
                ids = data["entity_id"]
                for e in ids if isinstance(ids, list) else [ids]:
                    st[e] = reported("on" if action == "turn_on" else "off", None, 0)
        c.hass.services = stub(async_call=AsyncMock(side_effect=service))
        return c, st

    @staticmethod
    def on(st):
        return {k[7:] for k, v in st.items() if k.startswith("switch.") and v.state == "on"}

    async def test_takes_over_and_reacts_to_wood(self):
        c, st = self.make()
        d = await c._async_update_data()
        self.assertEqual(self.on(st), {"oil_enable"})
        self.assertFalse(d["plant_unattended"])
        self.assertNotIn("house", d["live"]["modules"])
        self.assertIs(d["strategy"]["decisions"]["oil_enable"]["state"], True)
        st["binary_sensor.wood"] = reported("on", None, 0)
        await c._async_update_data()
        self.assertEqual(self.on(st), {"garage_load_pump", "garage_unload_pump"})
        await c._async_update_data()  # both switch reports confirmed
        st["switch.garage_load_pump"] = reported("off", None, 0)
        await c._async_update_data()
        self.assertEqual(self.on(st), {"garage_load_pump", "garage_unload_pump"})

    async def test_never_two_controllers(self):
        for legacy in ("on", "unavailable"):
            c, st = self.make(legacy=legacy)
            st["binary_sensor.wood"] = reported("on", None, 0)
            c.wood.hot_since = -1000
            d = await c._async_update_data()
            c.hass.services.async_call.assert_not_awaited()
            self.assertIn("bisherige Automation", d["live"]["modules"]["wood_pump"]["status"])
            self.assertIn("bisherige Automation", d["live"]["modules"]["plant_oil"]["status"])

    async def test_blocked_without_assignment_or_wood_release(self):
        for extra in ({"legacy_controller": None}, {"live_wood_pump_confirmed": False}, {"layer_pump": "switch.oil_enable"}):
            c, st = self.make(**extra)
            d = await c._async_update_data()
            c.hass.services.async_call.assert_not_awaited()
            self.assertIn("Gesperrt", d["live"]["modules"]["plant_oil"]["status"])
            self.assertTrue(d["plant_unattended"])
        self.assertEqual(missing_roles(c.config), ["oil_enable", "layer_pump"])

    async def test_trial_run_logs_lasting_deviation_only(self):
        c, st = self.make("read_only", "on")
        d = await c._async_update_data()
        self.assertIn("TEM würde EIN", d["live"]["modules"]["plant_oil"]["status"])
        self.assertFalse(d["live"]["modules"]["plant_oil"]["fault"])
        c.plant.groups["oil"].deviation_since -= 150
        d = await c._async_update_data()
        self.assertTrue(d["live"]["modules"]["plant_oil"]["fault"])
        self.assertEqual([e["key"] for e in c.journal.events if "Abweichung:" in e["detail"]], ["plant:compare:oil"])
        c.hass.services.async_call.assert_not_awaited()

    async def test_trial_list_survives_restart_and_busy_journal(self):
        c, st = self.make("read_only", "on")
        await c._async_update_data()
        c.plant.groups["oil"].deviation_since -= 150
        await c._async_update_data()
        await c._async_update_data()
        data = c.trial.data()
        self.assertEqual([(d["group"], d["target"], d["open"]) for d in data["deviations"]], [("oil", True, True)])
        st["switch.oil_enable"] = reported("on", None, 0)
        await c._async_update_data()
        data = c._journal_data()["trial"]
        self.assertFalse(data["deviations"][0]["open"])
        self.assertIsNotNone(data["deviations"][0]["end"])
        self.assertEqual(data["groups"]["oil"]["starts"], 1)
        fresh, _ = self.make("read_only", "on")
        fresh.store = stub(async_load=AsyncMock(return_value=json.loads(json.dumps(c._journal_data()))))
        await fresh.async_load_journal()
        self.assertEqual(fresh.trial.data(), data)

    async def test_trial_stops_when_tem_takes_over(self):
        c, st = self.make("live", "on")
        await c._async_update_data()
        c.plant.groups["oil"].deviation_since -= 150
        await c._async_update_data()
        c.hass.services.async_call.assert_not_awaited()
        st["automation.old"] = reported("off", None, 0)
        await c._async_update_data()
        self.assertFalse(c.trial.data()["deviations"][0]["open"])
        self.assertEqual(self.on(st), {"oil_enable"})

    def test_trial_data_is_checked_and_bounded(self):
        for bad in (None, [], {"deviations": 5, "groups": [], "started": 3}, {"deviations": [None, {"group": "x"}], "groups": {"oil": 1}}):
            self.assertEqual(Trial(bad).data()["deviations"], [])
        t, utc = Trial(), datetime(2027, 1, 2, tzinfo=timezone.utc)
        for i in range(500):
            t.observe("oil", i % 2 == 0, True, [False], "x", i*10, utc)
        self.assertEqual(len(t.data()["deviations"]), 200)
        self.assertEqual(t.data()["groups"]["oil"]["compared_s"], 4990)
        t.observe("oil", False, None, [None], "x", 9000, utc)
        self.assertEqual(t.data()["groups"]["oil"]["compared_s"], 4990)
        t.observe("oil", True, True, [False], "x", 9010, utc)
        entry = Trial(json.loads(json.dumps(t.data()))).data()["deviations"][-1]
        self.assertEqual((entry["open"], entry["end"]), (False, None))

    async def test_nobody_in_charge_is_reported(self):
        c, st = self.make("read_only", "off")
        d = await c._async_update_data()
        self.assertTrue(d["plant_unattended"])
        self.assertTrue(any("Niemand steuert" in e["detail"] for e in c.journal.events))

    async def test_disinfection_notifies(self):
        c, st = self.make()
        st.update({"schedule.hot": reported("on", None, 0), "switch.oil_enable": reported("on", None, 0),
                   "sensor.cellar_upper": reported(71, "°C", 0), "sensor.cellar_lower": reported(70, "°C", 0)})
        await c._async_update_data()
        calls = [x.args for x in c.hass.services.async_call.await_args_list]
        self.assertEqual([x[2]["entity_id"] for x in calls if x[0] == "notify"], [["notify.phone"]])
        self.assertNotIn("oil_enable", self.on(st))

    async def test_failed_command_is_repeated(self):
        c, st = self.make()
        c.hass.services.async_call.side_effect = RuntimeError("offline")
        with self.assertLogs(level="ERROR"):
            await c._async_update_data()
        c.plant.groups["oil"].deadline = 0
        with self.assertLogs(level="ERROR"):
            await c._async_update_data()
        self.assertEqual(c.plant.groups["oil"].attempts, 2)


if __name__ == "__main__":
    unittest.main()
