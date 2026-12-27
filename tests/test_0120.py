"""Full-vehicle architecture, deterministic slots and mass-aware contacts."""
import math, unittest
from dataclasses import FrozenInstanceError
from vehicle_dynamics import VehicleState, VehicleConfig, VehicleCommand, step_vehicle
from vehicle_contacts import overlap, resolve_pair
from vehicle_session import VehicleSession
from vehicles import VEHICLES
from world import get_all_stages
from physics import STEP

class MultiVehicleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.stage=get_all_stages()[0]

    def test_four_independent_states_and_slots(self):
        session=VehicleSession(self.stage)
        states=[session.add(i,VehicleConfig(k),(-4.5+i*3,0.,0.,0.)) for i,k in enumerate(('duster','niva','yugo','golf'))]
        self.assertEqual(len({id(s.assist) for s in states}),4)
        with self.assertRaises(ValueError): session.add(4,VehicleConfig(),(0.,0.,0.,0.))
        with self.assertRaises(ValueError): session.add(1,VehicleConfig(),(0.,0.,0.,0.))
        for _ in range(90): frame=session.step({0:VehicleCommand(1.),1:VehicleCommand(.6),2:VehicleCommand(),3:VehicleCommand(.8)})
        self.assertEqual(frame.tick,90);self.assertEqual(len(frame.vehicles),4)
        self.assertGreater(states[0].speed,0);self.assertGreater(states[1].speed,0);self.assertEqual(states[2].speed,0);self.assertGreater(states[3].speed,0)
        self.assertEqual(states[2].car_z,0)
        with self.assertRaises(FrozenInstanceError): frame.vehicles[0].speed=99
        session.remove(2);self.assertEqual(len(session.snapshot()),3)

    def test_single_slot_matches_direct_step(self):
        session=VehicleSession(self.stage);cfg=VehicleConfig('niva','BALANCED');s=session.add(0,cfg,(0.,0.,0.,0.));ref=VehicleState()
        for t in range(180):
            c=VehicleCommand(1.,steering=.5 if 60<=t<90 else 0.,hold=20<=t<60)
            session.step({0:c});step_vehicle(ref,cfg,self.stage,c);ref.split_banner_timer=max(0.,ref.split_banner_timer-STEP)
            self.assertEqual(s,ref)

    def test_mass_momentum_and_separation(self):
        a,b=VehicleState(vz=12.),VehicleState(car_z=3.,vz=2.);ca,cb=VehicleConfig('defender'),VehicleConfig('yugo')
        ma,mb=(VEHICLES[c.car_key]['mass'] for c in (ca,cb));p=ma*a.vz+mb*b.vz
        hit=resolve_pair(a,ca,b,cb);self.assertIsNotNone(hit);self.assertGreater(hit.impulse,0)
        self.assertAlmostEqual(ma*a.vz+mb*b.vz,p);self.assertGreater(b.vz-2.,12.-a.vz)
        self.assertLess(a.car_z,0.);self.assertGreater(b.car_z,3.)
        self.assertAlmostEqual(a.speed,a.vz);self.assertAlmostEqual(b.speed,b.vz)
        again=resolve_pair(a,ca,b,cb)
        if again: self.assertEqual(again.impulse,0.)

    def test_no_cross_level_or_loop_contacts(self):
        a=VehicleState();b=VehicleState(car_y=3.)
        self.assertIsNone(overlap(a,VehicleConfig(),b,VehicleConfig()))
        b.car_y=0.; b.in_loop={'dummy':True}
        self.assertIsNone(resolve_pair(a,VehicleConfig(),b,VehicleConfig()))

    def test_rotated_side_contact(self):
        a=VehicleState(vx=8.,car_yaw=math.pi/2); b=VehicleState(car_x=2.5,car_yaw=math.pi/4)
        hit=resolve_pair(a,VehicleConfig(),b,VehicleConfig('panda'));self.assertIsNotNone(hit)
        self.assertGreater(math.hypot(b.vx,b.vz),0.);self.assertLess(math.hypot(a.vx,a.vz),8.)

    def test_session_contact_and_determinism(self):
        def create(order):
            s=VehicleSession(self.stage)
            for i in order:
                v=s.add(i,VehicleConfig(('defender','yugo','niva','golf')[i]),(0.,0.,i*3.3,0.));v.vz=v.speed=10.-i*2
            return s
        a,b=create(range(4)),create(reversed(range(4))); hits=0
        for _ in range(45):
            fa=a.step({});fb=b.step({});self.assertEqual(fa,fb);hits+=len(fa.contacts)
        self.assertGreater(hits,0)
        self.assertTrue(all(math.isfinite(x) for v in a.snapshot() for x in (*v.pose,*v.velocity)))

    def test_invalid_commands_and_manual_gears(self):
        s=VehicleSession(self.stage);a=s.add(0,VehicleConfig(auto_gear=False),(0.,0.,0.,0.));s.add(1,VehicleConfig(),(3.,0.,0.,0.))
        s.set_gear(0,2);self.assertEqual(a.gear,2)
        with self.assertRaises(ValueError): s.set_gear(1,2)
        with self.assertRaises(ValueError): s.step({0:VehicleCommand(float('nan'))})
        with self.assertRaises(ValueError): s.step({3:VehicleCommand()})
        self.assertEqual(s.tick,0)
