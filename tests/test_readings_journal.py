import unittest
from datetime import datetime, timedelta, timezone
from custom_components.thermal_energy_manager.readings import normalize_reading
from custom_components.thermal_energy_manager.journal import Journal, MAX_EVENTS

class ReadingTests(unittest.TestCase):
    def test_power_zero(self):
        self.assertEqual(normalize_reading("0", "W", "power", 0, 180)[0], 0)
    def test_power_conversion(self):
        self.assertEqual(normalize_reading("1.5", "kW", "power", 0, 180)[0], 1500)
    def test_power_invalid(self):
        for raw, unit, age in [("-3","W",0),("1","kWh",0),("unavailable","W",0),("10","W",181),("nan","W",0),("3",None,0)]:
            val, reason=normalize_reading(raw,unit,"power",age,180)
            self.assertIsNone(val)
            self.assertTrue(reason)
    def test_temperature(self):
        self.assertEqual(normalize_reading("68","°F","temperature",0,180)[0],20.0)
        self.assertEqual(normalize_reading("-10.5","°C","temperature",0,180)[0],-10.5)
        self.assertIsNone(normalize_reading("893.8","°C","temperature",0,180)[0])
    def test_switch_does_not_invent_physical_feedback(self):
        val,reason=normalize_reading("on",None,"switch",100000,180)
        self.assertIs(val,True)
        self.assertIn("keine physische",reason)
        self.assertIsNone(normalize_reading("unknown",None,"binary",1,180)[0])

class JournalTests(unittest.TestCase):
    def test_deduplication(self):
        now=datetime.now(timezone.utc)
        j=Journal()
        self.assertTrue(j.observe("test",False,"Start","No",now))
        self.assertFalse(j.observe("test",False,"Start","No",now))
        self.assertTrue(j.observe("test",True,"Start","Yes",now))
        self.assertEqual(len(j.events),2)
        self.assertEqual(j.recent()[0]["detail"],"Yes")
    def test_retention_and_reload(self):
        now=datetime.now(timezone.utc)
        j=Journal()
        j.observe("old",True,"Old","Old",now-timedelta(days=91))
        j.observe("new",True,"New","New",now)
        self.assertTrue(j.prune(now))
        self.assertEqual(len(j.events),1)
        restored=Journal(j.events)
        self.assertEqual(restored.events,j.events)
    def test_malformed_storage(self):
        j=Journal([None,{},{"at":"bad","key":"x","title":"x","detail":"x","level":"x"}])
        self.assertEqual(j.events,[])
    def test_cap(self):
        now=datetime.now(timezone.utc)
        j=Journal([{"at":now.isoformat(),"key":str(i),"title":"Event","detail":"test","level":"info"} for i in range(MAX_EVENTS+2)])
        self.assertEqual(len(j.events),MAX_EVENTS)

if __name__=="__main__":
    unittest.main()
