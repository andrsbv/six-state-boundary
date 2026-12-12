import io
import unittest
from pathlib import Path

from sixstate import projected, replay


class GridTests(unittest.TestCase):
    def test_strict_schedule(self):
        for t in [[999]*3, [1001]*3, [1000, 2000, 1000], [2048000]*3, [1e3]*3]:
            with self.assertRaises(ValueError):
                projected(t, [1, 2, 3])
        for e in [[-1]*3, [1001]*3, [True]*3, [1, 2], [1, 0.5, 3]]:
            with self.assertRaises(ValueError):
                projected([1000]*3, e)

    def test_empty_box(self):
        result = projected([1024000]*3, [0, 0, 510000])
        self.assertIsNone(result["interval"])
        self.assertEqual(result["decision"], "incompatible")

    def test_synthetic_replay(self):
        with (Path(__file__).resolve().parents[1] / "examples/seed-8.csv").open() as f:
            out = replay(f, method="projected")
        self.assertEqual(out["first_stop"]["row"], 9)
        self.assertEqual(out["first_stop"]["pairs"], 768000)
        self.assertEqual(out["first_stop"]["decision"], "negative")
        with self.assertRaises(ValueError):
            replay(io.StringIO("nx,ny,nz,ex,ey,ez\n500,500,500,0,0,0\n"), method="projected")
