"""Pure model and execution adapter tests using fictional values only."""
import unittest
from custom_components.thermal_energy_manager.const import DEFAULTS, NORMAL_LIVE_ACTORS
from custom_components.thermal_energy_manager.strategy import PlantStrategy, aggregate_demand
from custom_components.thermal_energy_manager.live import CirculationLive

class StrategyTests(unittest.TestCase):
    def setUp(self):
        self.cfg = dict(DEFAULTS)
        self.model = PlantStrategy()
        self.values = dict(cellar_upper=55, cellar_lower=62, garage_upper=40,
                           garage_middle=35, garage_lower=30, wood_active=True,
                           wood_pump=True, oil_enable=False, heating_storage_target=55)
    def run_model(self, now, release=True, rooms=(True,False,False)):
        return self.model.evaluate(self.cfg,now,12,self.values,[],release,{},rooms)
    def test_pure_models_and_wood_contact(self):
        self.run_model(0)
        d=self.run_model(60)['decisions']
        self.assertIs(d['garage_load_pump']['state'],True)
        self.assertIs(d['layer_pump']['state'],True)
        self.assertIs(d['wood_pump']['state'],True)
        self.assertIs(d['oil_enable']['state'],False)
        self.values.update(wood_active=False,wood_pump=False)
        d=self.run_model(61,False)
        self.assertIsNone(d['decisions']['wood_pump']['state'])
        self.assertEqual(d['wood_pump_changes'],1)
    def test_unknown_demand_no_transfer_or_oil(self):
        result=self.run_model(0,rooms=(None,False,False))
        self.assertIsNone(result['decisions']['garage_load_pump']['state'])
        self.assertIsNone(result['decisions']['heating_pump_1']['state'])
        self.assertIsNone(aggregate_demand([False,None]))
        self.assertIs(aggregate_demand([True,None]),True)
    def test_transfer_direction_exclusive(self):
        self.values.update(garage_upper=70,garage_middle=60,garage_lower=50)
        self.run_model(0)
        d=self.run_model(60)['decisions']
        self.assertIs(d['garage_unload_pump']['state'],True)
        self.assertIs(d['garage_load_pump']['state'],False)

class CirculationTests(unittest.TestCase):
    def setUp(self):
        self.cfg=dict(DEFAULTS,operation_mode='live',live_house_store_max=80,live_garage_store_max=90)
        self.values=dict(cellar_upper=60,cellar_lower=62,garage_upper=45,garage_middle=40,garage_lower=35,
                         wood_active=True,oil_enable=False,garage_load_pump=False,garage_unload_pump=False,
                         layer_pump=False,heating_pump_1=False)
        self.readings={k:{'age_s':0} for k in self.values}
        self.rooms={1:True,2:True,3:True}
        for actor in ('layer_pump','garage_load_pump','garage_unload_pump','heating_pump_1','wood_pump','oil_enable','dhw_pump','heat_pump_enable'):
            self.cfg.update({actor:'switch.test_'+actor, f'live_{actor}_enabled':True, f'live_{actor}_confirmed':True,
                             f'live_{actor}_permit':'binary_sensor.test_'+actor})
    def plan(self,runner,now=0,desired=True,permit=True):
        return runner.plan(self.cfg,now,False,self.values,self.readings,permit,0,{'state':desired},self.rooms)
    def test_actual_normal_pump_request_and_simulation(self):
        runner=CirculationLive('layer_pump')
        self.assertIs(self.plan(runner)[1],True)
        runner.sent(True,0)
        self.values['layer_pump']=True
        self.assertIsNone(self.plan(runner,1)[1])
        self.assertIs(self.plan(runner,2,False)[1],False)
        self.cfg['operation_mode']='read_only'
        self.assertIsNone(self.plan(runner,3,False)[1])
    def test_never_authorize_excluded_actors(self):
        for actor in ('wood_pump','oil_enable','dhw_pump','heat_pump_enable'):
            self.assertNotIn(actor,NORMAL_LIVE_ACTORS)
            self.assertIsNone(self.plan(CirculationLive(actor))[1])
    def test_missing_permit_and_stale_room_and_temperature(self):
        runner=CirculationLive('heating_pump_1')
        self.assertIsNone(self.plan(runner,permit=False)[1])
        self.rooms[1]=False
        self.assertIsNone(self.plan(runner)[1])
        self.rooms[1]=True
        self.readings['cellar_upper']['age_s']=61
        self.assertIsNone(self.plan(runner)[1])
    def test_load_continuous_fresh_temperature_and_opposite(self):
        runner=CirculationLive('garage_load_pump')
        self.assertIsNone(self.plan(runner,0)[1])
        self.values['cellar_upper']=54
        self.assertIsNone(self.plan(runner,599)[1])
        self.values['cellar_upper']=55
        self.assertIsNone(self.plan(runner,600)[1])
        self.assertIsNone(self.plan(runner,1199)[1])
        self.assertIs(self.plan(runner,1200)[1],True)
        self.values['garage_unload_pump']=True
        self.assertIsNone(self.plan(runner,1201)[1])
