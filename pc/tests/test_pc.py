"""Host tests for the DeskQi PC unit. Pure stdlib, no camera, no ESP32.

Run: python3 -m unittest discover -s pc/tests -v   (from repo root)
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from deskqi_pc.brain import BrainConfig, DeskBrain
from deskqi_pc.detector import Detection, PhoneFix, pick_phone
from deskqi_pc.geometry import AffineCalibration
from deskqi_pc.link import FakeLink, format_centre_command


def fix(x, y, conf=0.9):
    return PhoneFix(x, y, conf, 150.0, 75.0)


class GeometryTests(unittest.TestCase):
    def test_identity_scale(self):
        cal = AffineCalibration.identity_scale(0.5, (100, 50))
        self.assertEqual(cal.to_mm(100, 50), (0.0, 0.0))
        self.assertEqual(cal.to_mm(300, 250), (100.0, 100.0))

    def test_affine_fit_recovers_transform(self):
        truth = AffineCalibration(0.5, 0.02, -10.0, -0.01, 0.48, 5.0)
        pixels = [(0, 0), (1000, 0), (0, 800), (1000, 800), (500, 400)]
        pairs = [(p, truth.to_mm(*p)) for p in pixels]
        fitted = AffineCalibration.fit(pairs)
        self.assertLess(fitted.residual_mm(pairs), 1e-6)
        gx, gy = fitted.to_mm(640, 360)
        tx, ty = truth.to_mm(640, 360)
        self.assertAlmostEqual(gx, tx, places=6)
        self.assertAlmostEqual(gy, ty, places=6)

    def test_fit_rejects_too_few_and_collinear(self):
        with self.assertRaises(ValueError):
            AffineCalibration.fit([((0, 0), (0, 0)), ((1, 1), (1, 1))])
        with self.assertRaises(ValueError):
            AffineCalibration.fit([((0, 0), (0, 0)), ((1, 1), (1, 1)),
                                   ((2, 2), (2, 2))])


class DetectorTests(unittest.TestCase):
    def setUp(self):
        self.cal = AffineCalibration.identity_scale(0.5)  # 2 px per mm

    def test_picks_phone_and_converts_centre(self):
        det = Detection(290, 165, 390, 315, 0.9)  # 50x75 mm box... too small
        self.assertIsNone(pick_phone([det], self.cal))
        det = Detection(200, 100, 350, 400, 0.9)  # 75 x 150 mm phone
        picked = pick_phone([det], self.cal)
        self.assertIsNotNone(picked)
        self.assertAlmostEqual(picked.x_mm, 137.5)
        self.assertAlmostEqual(picked.y_mm, 125.0)

    def test_rejects_laptop_hand_and_low_confidence(self):
        laptop = Detection(0, 0, 640, 440, 0.95, "laptop")
        big_phone_label = Detection(0, 0, 640, 440, 0.95, "phone")
        unsure = Detection(200, 100, 350, 400, 0.3, "phone")
        self.assertIsNone(pick_phone([laptop], self.cal))
        self.assertIsNone(pick_phone([big_phone_label], self.cal))
        self.assertIsNone(pick_phone([unsure], self.cal))

    def test_most_confident_phone_wins(self):
        a = Detection(200, 100, 350, 400, 0.7, "cell phone")
        b = Detection(400, 100, 550, 400, 0.95, "phone")
        picked = pick_phone([a, b], self.cal)
        self.assertAlmostEqual(picked.confidence, 0.95)

    def test_from_dict_centre_form(self):
        det = Detection.from_dict({"cx": 100, "cy": 50, "w": 40, "h": 20,
                                   "confidence": 0.8})
        self.assertEqual(det.centre_px, (100.0, 50.0))


class BrainTests(unittest.TestCase):
    def test_stable_phone_drives_once(self):
        brain = DeskBrain()
        self.assertEqual(brain.observe(fix(170, 120), 0.0), [])
        self.assertEqual(brain.observe(fix(171, 119), 0.5), [])
        cmds = brain.observe(fix(169, 121), 1.0)
        self.assertEqual(len(cmds), 2)
        self.assertTrue(cmds[0].startswith("centre 170.0 120.0"))
        self.assertEqual(cmds[1], "scan")

    def test_jitter_while_charging_is_ignored(self):
        brain = DeskBrain()
        for i in range(3):
            brain.observe(fix(170, 120), i * 0.5)
        for i in range(3, 9):
            self.assertEqual(brain.observe(fix(172, 118), i * 0.5), [])

    def test_moved_phone_redrives(self):
        brain = DeskBrain()
        for i in range(3):
            brain.observe(fix(100, 100), i * 0.5)
        cmds = []
        for i in range(3, 6):
            cmds = brain.observe(fix(260, 60), i * 0.5)
        self.assertTrue(cmds[0].startswith("centre 260.0 60.0"))
        self.assertEqual(cmds[1], "scan")

    def test_unstable_fix_never_drives(self):
        brain = DeskBrain()
        for i, (x, y) in enumerate([(50, 50), (300, 200), (60, 210),
                                    (310, 40), (55, 55)]):
            self.assertEqual(brain.observe(fix(x, y), i * 0.5), [])

    def test_outside_travel_and_low_confidence_ignored(self):
        brain = DeskBrain()
        for i in range(4):
            self.assertEqual(brain.observe(fix(999, 120), i * 0.5), [])
            self.assertEqual(brain.observe(fix(170, 120, 0.2), i * 0.5), [])

    def test_phone_lifted_parks_after_timeout(self):
        brain = DeskBrain(BrainConfig(lost_after_s=5.0))
        for i in range(3):
            brain.observe(fix(170, 120), i * 0.5)
        self.assertEqual(brain.observe(None, 3.0), [])
        self.assertEqual(brain.observe(None, 5.9), [])
        self.assertEqual(brain.observe(None, 6.0), ["park"])
        self.assertEqual(brain.observe(None, 9.0), [])  # parks once

    def test_no_phone_no_commands(self):
        brain = DeskBrain()
        for i in range(20):
            self.assertEqual(brain.observe(None, i * 0.5), [])


class LinkTests(unittest.TestCase):
    def test_centre_command_format_and_clamp(self):
        self.assertEqual(format_centre_command(170.04, 119.96, 0.9),
                         "centre 170.0 120.0 0.90")
        self.assertEqual(format_centre_command(0, 0, 1.7),
                         "centre 0.0 0.0 1.00")

    def test_fake_link_records(self):
        link = FakeLink()
        link.send_all(["centre 1.0 2.0 0.90", "scan"])
        self.assertEqual(link.sent, ["centre 1.0 2.0 0.90", "scan"])


if __name__ == "__main__":
    unittest.main()
