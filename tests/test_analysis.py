import csv
import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import numpy as np
import skrf as rf

from rf_passive_toolkit import analyze, summarize
from rf_passive_toolkit.__main__ import main

EX = Path(__file__).resolve().parents[1] / "examples"
FOUR = [1, 2, 3, 4]


def network(s, z0=50):
    return rf.Network(f=[1e9], s=np.array([s], dtype=complex), z0=z0, f_unit="Hz")


class Measurements(unittest.TestCase):
    def test_capacitor(self):
        rows = analyze(EX / "capacitor.s2p", "capacitor", [1, 2])
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertAlmostEqual(row["c_fF"], 100)
            self.assertAlmostEqual(row["r_ohm"], 2)
            self.assertAlmostEqual(row["q"], 1 / (4 * np.pi * row["frequency_hz"] * 1e-13))

    def test_inductor(self):
        row = analyze(EX / "inductor.s2p", "inductor", [2, 1])[-1]
        self.assertAlmostEqual(row["l_pH"], 300)
        self.assertAlmostEqual(row["q"], 12 * np.pi)

    def test_wrong_reactance(self):
        rows = analyze(EX / "capacitor.s2p", "inductor", [1, 2])
        self.assertTrue(np.isnan(rows[0]["l_pH"]))
        self.assertTrue(np.isnan(rows[0]["q"]))
        self.assertEqual(summarize(rows)[-1]["finite"], 0)

    def test_floating_common_mode(self):
        z = 2 + 4j
        r = (z - 100) / (z + 100)
        s = np.ones((2, 2)) / 2 + r * np.array([[1, -1], [-1, 1]]) / 2
        row = analyze(network(s), "inductor", [1, 2])[0]
        self.assertAlmostEqual(row["r_ohm"], 2)
        self.assertAlmostEqual(row["q"], 2)

    def test_floating_differential_rejected(self):
        with self.assertRaisesRegex(ValueError, "singular"):
            analyze(network(np.eye(2)), "inductor", [1, 2])

    def test_modal_normalization(self):
        row = analyze(EX / "windings.s4p", "windings", FOUR)[0]
        for mode in ("odd", "even"):
            self.assertAlmostEqual(row[mode + "_l_pH"], 300)
            self.assertAlmostEqual(row[mode + "_r_ohm"], 1)

    def test_coupled_winding_polarity(self):
        t = np.array([[1, -1, 1, -1], [1, -1, -1, 1]]) / 2
        z = 1j * (t.T @ np.diag([4., 2.]) @ t) + np.eye(4)
        n = network(np.linalg.solve(z + 50 * np.eye(4), z - 50 * np.eye(4)))
        self.assertAlmostEqual(analyze(n, "windings", FOUR)[0]["even_q"], 4)
        self.assertAlmostEqual(analyze(n, "windings", [1, 2, 4, 3])[0]["even_q"], 2)

    def test_line(self):
        for row in analyze(EX / "line.s4p", "line", FOUR):
            self.assertAlmostEqual(row["diff_re_ohm"], 90)
            self.assertAlmostEqual(row["common_re_ohm"], 35)
            self.assertAlmostEqual(row["mode_coupling_ratio"], 0)

    def test_line_with_shorted_grounds(self):
        fixture = rf.Network()
        fixture.read_touchstone(str(EX / "line.s4p"))
        line = fixture.z[0]
        zz = np.eye(8, dtype=complex) * 50
        zz[4:, 4:] = line + np.eye(4) * 2
        zz[:4, 4:] = zz[4:, :4] = np.eye(4) * 10
        s = np.linalg.solve(zz + np.eye(8)*50, zz - np.eye(8)*50)
        row = analyze(network(s), "line", [5, 6, 7, 8], short=FOUR)[0]
        self.assertAlmostEqual(row["even_re_ohm"], 70)
        self.assertAlmostEqual(row["odd_re_ohm"], 45)

    def test_hybrid(self):
        row = analyze(EX / "hybrid.s4p", "hybrid", FOUR)[0]
        self.assertAlmostEqual(row["through_db"], -10*np.log10(2))
        self.assertAlmostEqual(row["imbalance_db"], 0)
        self.assertEqual(row["phase_error_deg"], 0)
        self.assertEqual(row["isolation_db"], np.inf)

    def test_differential_hybrid(self):
        path = EX / "differential_hybrid.s8p"
        row = analyze(path, "hybrid", range(1, 9))[0]
        self.assertAlmostEqual(row["phase_deg"], 90)
        row = analyze(path, "hybrid", [1, 2, 3, 4, 6, 5, 7, 8], target=-90)[0]
        self.assertAlmostEqual(row["phase_deg"], -90)
        self.assertAlmostEqual(row["phase_error_deg"], 0)

    def test_no_transmission(self):
        row = analyze(network(np.zeros((4, 4))), "hybrid", FOUR)[0]
        self.assertTrue(np.isnan(row["phase_deg"]))

    def test_bad_ports(self):
        for ports in ([0, 1], [1, 1], [1, 2, 3], [1, 3]):
            with self.assertRaises(ValueError):
                analyze(EX / "capacitor.s2p", "capacitor", ports)

    def test_unequal_z0(self):
        with self.assertRaisesRegex(ValueError, "renormalize"):
            analyze(network(np.zeros((2, 2)), [50, 75]), "capacitor", [1, 2])

    def test_summary(self):
        rows = analyze(EX / "capacitor.s2p", "capacitor", [1, 2])
        table = {row["metric"]: row for row in summarize(rows)}
        self.assertAlmostEqual(table["c_fF"]["median"], 100)
        self.assertEqual(table["q"]["finite"], 4)

    def test_cli(self):
        buf = io.StringIO()
        argv = ["rfpassive", "inductor", str(EX / "inductor.s2p"), "--ports", "1", "2"]
        with patch.object(sys, "argv", argv), redirect_stdout(buf):
            main()
        self.assertEqual(len(list(csv.DictReader(io.StringIO(buf.getvalue())))), 4)


if __name__ == "__main__":
    unittest.main()

