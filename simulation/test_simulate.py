"""Host tests for the DeskQi simulator. Pure stdlib, no hardware.
Run: python3 -m unittest discover -s simulation -v
"""
import math, random, subprocess, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import simulate

def one(strategy, phone=(200.0, 150.0), seed=3):
    sim = simulate.Sim(phone, strategy, random.Random(seed))
    locked = sim.search_camera() if strategy == "camera" else sim.search()
    return sim, locked

class SimulatorTests(unittest.TestCase):
    def test_camera_converges_near_phone_centre(self):
        sim, locked = one("camera", (312.0, 148.0), seed=7)
        self.assertIsNotNone(locked)
        self.assertLess(math.dist(locked, (312.0, 148.0)), 28.0)
        self.assertLess(sim.time_s, 30.0)
    def test_all_strategies_find_phone(self):
        for s in ("camera", "zone", "serpentine", "spiral"):
            _, locked = one(s)
            self.assertIsNotNone(locked, s)
    def test_camera_probes_far_less_than_scan(self):
        cam, _ = one("camera"); serp, _ = one("serpentine")
        self.assertLess(cam.probes, serp.probes)
    def test_paired_trials_camera_fastest(self):
        found, times, errors, _ = simulate.run_trials("camera", 50, 7)
        self.assertEqual(found, 50)
        self.assertLess(sum(times)/len(times), 20.0)
    def test_cli_compare_runs(self):
        out = subprocess.run([sys.executable, str(HERE/"simulate.py"),
            "--compare", "--trials", "20", "--seed", "7"],
            capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("camera", out.stdout)

if __name__ == "__main__":
    unittest.main()
