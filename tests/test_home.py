import unittest
from itertools import product
from home import SmartHome, Reading, LegacyLamp, LampAdapter, LampCreator, SwitchCreator, EventBus, PowerCommand
from baseline import legacy_decide

class HomeTests(unittest.TestCase):
    def setUp(self):
        self.home = SmartHome()
    def update(self, temp=22, lux=250, motion=False, leak=False):
        return self.home.update_sensors(dict(temperature=temp,lux=lux,motion=motion,leak=leak))
    def test_home_dark_motion(self):
        self.assertTrue(self.update(lux=100,motion=True)["devices"]["light"])
    def test_home_bright_motion(self):
        self.assertFalse(self.update(lux=150,motion=True)["devices"]["light"])
    def test_home_temperature_boundary(self):
        self.assertFalse(self.update(temp=25.9)["devices"]["fan"])
        self.assertTrue(self.update(temp=26)["devices"]["fan"])
    def test_away_motion(self):
        self.home.set_mode("Away")
        self.assertTrue(self.update(motion=True)["devices"]["alarm"])
    def test_night_threshold(self):
        self.home.set_mode("Night")
        self.assertFalse(self.update(lux=50,motion=True)["devices"]["light"])
        self.assertTrue(self.update(lux=49,motion=True)["devices"]["light"])
    def test_leak_priority(self):
        for mode in self.home.POLICIES:
            self.home.set_mode(mode)
            d=self.update(leak=True)["devices"]
            self.assertEqual((d["valve"],d["alarm"]),(False,True))
    def test_block_alarm_silencing(self):
        self.update(leak=True)
        with self.assertRaises(ValueError): self.home.manual("alarm",False)
    def test_block_away_alarm_silencing(self):
        self.home.set_mode("Away")
        self.update(motion=True)
        with self.assertRaises(ValueError): self.home.manual("alarm",False)
    def test_recovery(self):
        self.update(leak=True)
        d=self.update(leak=False)["devices"]
        self.assertEqual((d["valve"],d["alarm"]),(True,False))
    def test_manual_next_event(self):
        self.assertTrue(self.home.manual("light",True)["devices"]["light"])
        self.assertFalse(self.update()["devices"]["light"])
    def test_invalid_input_atomic(self):
        before=self.home.snapshot()
        with self.assertRaises(ValueError): self.update(temp=100)
        self.assertEqual(before,self.home.snapshot())
    def test_adapter_and_command(self):
        lamp=LegacyLamp()
        obj=LampAdapter(lamp)
        PowerCommand(obj,True).execute()
        self.assertEqual(lamp.level,100)
        PowerCommand(obj,False).execute()
        self.assertEqual(lamp.level,0)
    def test_factory_products(self):
        self.assertIsInstance(LampCreator().create(), LampAdapter)
        self.assertFalse(SwitchCreator().create().is_on)
    def test_observer(self):
        bus=EventBus(); seen=[]; bus.subscribe(seen.append)
        bus.publish(Reading())
        self.assertEqual(seen,[Reading()])
    def test_refactoring_equivalence(self):
        # 3 modes × 5 temperatures × 6 light levels × 2 motion × 2 leak = 360
        for mode,t,l,m,w in product(self.home.POLICIES,[22,25.9,26,28,30],[0,49,50,149,150,250],[False,True],[False,True]):
            self.home.set_mode(mode)
            self.assertEqual(self.update(t,l,m,w)["devices"],legacy_decide(mode,Reading(t,l,m,w)))
    def test_audit_bound(self):
        for _ in range(60): self.update()
        self.assertEqual(len(self.home.snapshot()["events"]),50)

if __name__ == "__main__":
    unittest.main()
