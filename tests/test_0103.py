import unittest
from collections import deque
from cockpit import gear_position, gear_motion
from vehicles import VEHICLES

class ShifterTests(unittest.TestCase):
    def test_patterns_distinct_for_each_vehicle(self):
        for car in VEHICLES.values():
            count=car['gears']; coords=[gear_position(g,count) for g in range(-1,count+1)]
            self.assertEqual(len(set(coords)),len(coords))
            self.assertEqual(gear_position(0,count),(0.,0.))
            self.assertEqual(gear_position(1,count),(-1.,-1.))
            self.assertEqual(gear_position(count+1,count),(0.,0.))
    def test_transition_via_neutral_and_replay(self):
        frames=deque([tuple([0]*10+[2])]*15+[tuple([0]*10+[3])]*12)
        self.assertEqual(gear_motion(frames,15,3,5),gear_position(2,5))
        self.assertEqual(gear_motion(frames,19.5,3,5),(-.5,0.))
        self.assertEqual(gear_motion(frames,24,3,5),gear_position(3,5))
        self.assertEqual(gear_motion(frames,19.5,3,5),gear_motion(frames,19.5,3,5))
        self.assertEqual(gear_motion(frames,13,2,5),gear_position(2,5))
    def test_empty_and_mismatched_telemetry(self):
        self.assertEqual(gear_motion([],0,-1,6),gear_position(-1,6))
        self.assertEqual(gear_motion([(0,)*11],0,1,5),gear_position(1,5))
    def test_all_transitions_bounded(self):
        for n in (5,6):
            for a in range(-1,n+1):
                for b in range(-1,n+1):
                    frames=deque([tuple([0]*10+[a])]*12+[tuple([0]*10+[b])]*12)
                    for i in range(12,22):
                        x,y=gear_motion(frames,i,b,n)
                        self.assertLessEqual(abs(x),1.8)
                        self.assertLessEqual(abs(y),1.000001)
                    self.assertEqual(gear_motion(frames,23,b,n),gear_position(b,n))
