import unittest
from custom_components.thermal_energy_manager.const import DEFAULTS, TEST_HELPER
from custom_components.thermal_energy_manager.grid import grid_power
from custom_components.thermal_energy_manager.readings import normalize_reading
from custom_components.thermal_energy_manager.execution import ExecutionTest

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

class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.cfg={**DEFAULTS,"operation_mode":"execution_test"}
        self.runner=ExecutionTest()
        self.valid={"solar_house":{"state":True,"age_unconfirmed":False}}

    def test_default_and_restart_block(self):
        self.assertIsNone(self.runner.plan(20,self.cfg,self.valid,False,"off"))
        with self.assertRaises(ValueError):
            self.runner.arm(10,DEFAULTS,"off",True)
        with self.assertRaises(ValueError):
            self.runner.arm(10,self.cfg,"off",False)
        with self.assertRaises(ValueError):
            self.runner.arm(10,self.cfg,None,True)
        with self.assertRaises(ValueError):
            self.runner.arm(10,{**self.cfg,"wood_pump":TEST_HELPER},"off",True)

    def test_valid_on_off_dedup_stop(self):
        self.runner.arm(10,self.cfg,"off",True)
        self.assertEqual(self.runner.plan(20,self.cfg,self.valid,False,"off"),"turn_on")
        self.assertIsNone(self.runner.plan(21,self.cfg,self.valid,False,"on"))
        self.assertEqual(self.runner.plan(22,self.cfg,{"solar_house":{"state":False}},False,"on"),"turn_off")
        self.runner.stop()
        self.assertIsNone(self.runner.plan(23,self.cfg,self.valid,False,"off"))

    def test_expired_unknown_old_initializing_and_missing(self):
        self.runner.arm(10,self.cfg,"off",True)
        self.assertIsNone(self.runner.plan(20,self.cfg,self.valid,True,"off"))
        self.assertIsNone(self.runner.plan(20,self.cfg,{"solar_house":{"state":None}},False,"off"))
        self.assertIsNone(self.runner.plan(20,self.cfg,{"solar_house":{"state":True,"age_unconfirmed":True}},False,"off"))
        self.assertIsNone(self.runner.plan(910,self.cfg,self.valid,False,"off"))
        self.assertFalse(self.runner.snapshot(911,self.cfg,"off")["armed"])
        self.runner.arm(920,self.cfg,"off",True)
        self.assertIsNone(self.runner.plan(930,self.cfg,self.valid,False,"unavailable"))
        self.assertFalse(self.runner.snapshot(931,self.cfg,None)["armed"])

if __name__=="__main__":
    unittest.main()
