import unittest
from custom_components.thermal_energy_manager.const import DEFAULTS, resolved_config
from custom_components.thermal_energy_manager.grid import grid_power
from custom_components.thermal_energy_manager.readings import normalize_reading
from custom_components.thermal_energy_manager.live import SolarLive

class GridTests(unittest.TestCase):
    def test_signed_import_positive(self):
        for raw, expected in [(1200,(1200,0,1200,0)),(-1500,(0,1500,-1500,1500)),(0,(0,0,0,0))]:
            g=grid_power("signed","import",None,None,raw)
            self.assertEqual(tuple(g[k] for k in ("import_w","export_w","net_w","surplus_w")),expected)

    def test_signed_export_positive(self):
        for raw, expected in [(1200,(0,1200,-1200,1200)),(-1500,(1500,0,1500,0)),(0,(0,0,0,0))]:
            g=grid_power("signed","export",None,None,raw)
            self.assertEqual(tuple(g[k] for k in ("import_w","export_w","net_w","surplus_w")),expected)

    def test_no_direction_or_unavailable_keeps_unknown(self):
        g=grid_power("signed","unconfirmed",100,200,-200)
        self.assertEqual(g["signed_raw_w"],-200)
        self.assertIsNone(g["net_w"])
        self.assertIsNone(g["surplus_w"])
        self.assertIsNone(grid_power("signed","import",100,200,None)["net_w"])

    def test_separate_backward_compatible(self):
        g=grid_power("separate","unconfirmed",500,1750,-9999)
        self.assertEqual((g["net_w"],g["surplus_w"]),(-1250,1250))
        g=grid_power("separate","import",400,None,1750)
        self.assertEqual(g["import_w"],400)
        self.assertIsNone(g["surplus_w"])
        self.assertIsNone(grid_power("separate","import",-400,500,None)["net_w"])

    def test_signed_conversion_and_freshness(self):
        self.assertEqual(normalize_reading("-1.5","kW","signed_power",0,180)[0],-1500)
        self.assertEqual(normalize_reading("0","W","signed_power",0,180)[0],0)
        for raw,unit,age in [("unavailable","W",0),("nan","W",0),("1","kWh",0),("-1","W",181)]:
            self.assertIsNone(normalize_reading(raw,unit,"signed_power",age,180)[0])
        self.assertIsNone(normalize_reading("-10","W","power",0,180)[0])

class LiveTests(unittest.TestCase):
    def setUp(self):
        # Fictional values for software tests only; not installation recommendations.
        self.cfg={**DEFAULTS,"operation_mode":"live","live_house_enabled":True,
                  "live_house_confirmed":True,"live_house_permit":"binary_sensor.test_local_permit",
                  "house_solar_pump":"switch.test_solar","live_house_store_max":80,
                  "live_house_collector_min":5,"live_house_collector_max":95}
        self.values={"collector_house":70,"cellar_lower":50,"cellar_upper":55,"house_solar_pump":False}
        self.readings={k:{"age_s":0} for k in self.values}
        self.runner=SolarLive("house")
    def plan(self, now, permit=True, age=0, init=False):
        return self.runner.plan(self.cfg,now,init,self.values,self.readings,permit,age)

    def test_simulation_and_old_mode_never_commands(self):
        self.assertEqual(resolved_config({"operation_mode":"execution_test"})["operation_mode"],"read_only")
        self.cfg["operation_mode"]="read_only"
        self.assertIsNone(self.plan(300)[1])
        self.assertIsNone(self.plan(999)[1])

    def test_real_model_on_off_hysteresis_feedback(self):
        self.assertIsNone(self.plan(0)[1])
        self.assertIsNone(self.plan(59)[1])
        self.assertIs(self.plan(60)[1],True)
        self.runner.sent(True,60)
        self.assertIsNone(self.plan(65)[1])
        self.values["house_solar_pump"]=True
        self.assertIsNone(self.plan(70)[1])
        self.values["collector_house"]=51
        self.assertIsNone(self.plan(71)[1])
        self.assertIs(self.plan(131)[1],False)

    def test_local_permit_missing_stale_boundaries_and_conflict(self):
        self.assertIsNone(self.plan(0,False)[1])
        self.assertIsNone(self.plan(100,True,61)[1])
        self.values["cellar_upper"]=80
        self.assertIn("Betriebsgrenzen",self.plan(100)[0])
        self.values["cellar_upper"]=55
        self.readings["cellar_lower"]["age_s"]=61
        self.assertIn("zu alt",self.plan(100)[0])
        self.readings["cellar_lower"]["age_s"]=0
        self.cfg["wood_pump"]="switch.test_solar"
        self.assertIn("eindeutiger",self.plan(100)[0])

    def test_feedback_timeout_and_external_change(self):
        self.plan(0)
        self.assertIs(self.plan(60)[1],True)
        self.runner.sent(True,60)
        self.assertIsNone(self.plan(80)[1])
        self.assertTrue(self.runner.fault)
        self.runner=SolarLive("house")
        self.plan(100)
        self.values["house_solar_pump"]=True
        self.assertIn("externe Zustandsänderung",self.plan(101)[0])

if __name__=="__main__":
    unittest.main()
