import unittest
from custom_components.thermal_energy_manager.core import Differential, StorageRelease, estimated_energy, finite_number

class CoreTests(unittest.TestCase):
    def test_numeric(self):
        for value in ("unknown", "nan", "inf", None, True, "unavailable"):
            self.assertIsNone(finite_number(value))
        self.assertEqual(finite_number("0"), 0)

    def test_energy(self):
        self.assertAlmostEqual(estimated_energy([80,60,40], 861, 45), 16.69, places=2)
        self.assertIsNone(estimated_energy([80,None,40], 861, 45))
        self.assertIsNone(estimated_energy([80,60,40], 0, 45))

    def test_solar_timers(self):
        r=Differential()
        def u(d,t): return r.update(d,t,3,2,60,60)
        self.assertFalse(u(3,0))
        self.assertFalse(u(2.5,50))
        self.assertFalse(u(3,60))
        self.assertFalse(u(3,119))
        self.assertTrue(u(3,120))
        self.assertTrue(u(2.5,150))
        self.assertTrue(u(2,180))
        self.assertTrue(u(2,239))
        self.assertFalse(u(2,240))
        self.assertIsNone(u(None,250))

    def test_loading(self):
        r=StorageRelease()
        def u(a,b,wood,t): return r.update(a,b,wood,t,55,52,600)
        self.assertFalse(u(55,55,True,0))
        self.assertFalse(u(54,55,True,599))
        self.assertFalse(u(55,55,True,600))
        self.assertFalse(u(55,55,True,1199))
        self.assertTrue(u(55,55,True,1200))
        self.assertTrue(u(53,55,True,1201))
        self.assertFalse(u(52,55,True,1202))
        self.assertIsNone(u(None,55,True,1203))
        self.assertFalse(u(55,55,False,2000))

    def test_restart_and_missing(self):
        d=Differential()
        self.assertFalse(d.update(4,0,3,2,60,60))
        self.assertIsNone(d.update(None,100,3,2,60,60))
        self.assertFalse(d.update(4,110,3,2,60,60))
        self.assertTrue(d.update(4,170,3,2,60,60))

if __name__=="__main__":
    unittest.main()
