import io
import tempfile
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from pathlib import Path

from cafa_ivr.cli import cmd_compare


class CompareTests(unittest.TestCase):
    def _run_compare(
        self,
        baseline_row,
        candidate_row,
        *,
        max_wer_delta=None,
        no_ceer_gate=False,
        max_cier_delta=0.02,
        no_cier_gate=False,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline = root / "baseline.csv"
            candidate = root / "candidate.csv"
            baseline.write_text(baseline_row, encoding="utf-8")
            candidate.write_text(candidate_row, encoding="utf-8")
            args = Namespace(
                baseline=str(baseline),
                candidate=str(candidate),
                max_asr_ifr_delta=0.02,
                max_ceer_delta=0.01,
                max_cier_delta=max_cier_delta,
                max_wer_delta=max_wer_delta,
                no_ceer_gate=no_ceer_gate,
                no_cier_gate=no_cier_gate,
            )
            output = io.StringIO()
            with redirect_stdout(output):
                cmd_compare(args)
            return output.getvalue()

    def test_valid_candidate_passes(self):
        row = "condition,asr_ifr,ceer,cier,wer\nOVERALL,0.10,0.02,0.05,0.20\n"
        output = self._run_compare(row, row, max_wer_delta=0.01)
        self.assertIn("CAFA-IVR release gate: PASS", output)

    def test_regression_fails(self):
        baseline = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,0.05\n"
        candidate = "condition,asr_ifr,ceer,cier\nOVERALL,0.15,0.02,0.05\n"
        with self.assertRaises(SystemExit) as raised:
            self._run_compare(baseline, candidate)
        self.assertEqual(raised.exception.code, 2)

    def test_missing_enabled_metric_fails_closed(self):
        baseline = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,0.05\n"
        candidate = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02\n"
        with self.assertRaises(SystemExit) as raised:
            self._run_compare(baseline, candidate)
        self.assertEqual(raised.exception.code, 2)

    def test_missing_ceer_can_be_explicitly_disabled(self):
        row = "condition,asr_ifr,cier\nOVERALL,0.10,0.05\n"
        output = self._run_compare(row, row, no_ceer_gate=True)
        self.assertIn("CAFA-IVR release gate: PASS", output)

    def test_nonnumeric_enabled_metric_fails_closed(self):
        baseline = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,0.05\n"
        candidate = "condition,asr_ifr,ceer,cier\nOVERALL,not-a-number,0.02,0.05\n"
        with self.assertRaises(SystemExit) as raised:
            self._run_compare(baseline, candidate)
        self.assertEqual(raised.exception.code, 2)

    def test_nonfinite_enabled_metric_fails_closed(self):
        baseline = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,0.05\n"
        candidate = "condition,asr_ifr,ceer,cier\nOVERALL,nan,0.02,0.05\n"
        with self.assertRaises(SystemExit) as raised:
            self._run_compare(baseline, candidate)
        self.assertEqual(raised.exception.code, 2)

    def test_empty_summary_fails_closed(self):
        baseline = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,0.05\n"
        candidate = "condition,asr_ifr,ceer,cier\n"
        with self.assertRaises(SystemExit) as raised:
            self._run_compare(baseline, candidate)
        self.assertEqual(raised.exception.code, 2)

    def test_cier_regression_fails_by_default(self):
        baseline = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,0.125\n"
        candidate = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,0.50\n"
        with self.assertRaises(SystemExit) as raised:
            self._run_compare(baseline, candidate)
        self.assertEqual(raised.exception.code, 2)

    def test_cier_gate_prints_in_order(self):
        row = "condition,asr_ifr,ceer,cier,wer\nOVERALL,0.10,0.02,0.05,0.20\n"
        output = self._run_compare(row, row, max_wer_delta=0.01)
        order = [
            output.index("asr_ifr:"),
            output.index("ceer:"),
            output.index("cier:"),
            output.index("wer:"),
        ]
        self.assertEqual(order, sorted(order))

    def test_missing_cier_fails_closed(self):
        baseline = "condition,asr_ifr,ceer\nOVERALL,0.10,0.02\n"
        candidate = "condition,asr_ifr,ceer\nOVERALL,0.10,0.02\n"
        with self.assertRaises(SystemExit) as raised:
            self._run_compare(baseline, candidate)
        self.assertEqual(raised.exception.code, 2)

    def test_missing_cier_can_be_explicitly_disabled(self):
        row = "condition,asr_ifr,ceer\nOVERALL,0.10,0.02\n"
        output = self._run_compare(row, row, no_cier_gate=True)
        self.assertIn("CAFA-IVR release gate: PASS", output)
        self.assertNotIn("cier:", output)

    def test_custom_max_cier_delta_allows_regression(self):
        baseline = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,0.125\n"
        candidate = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,0.50\n"
        output = self._run_compare(
            baseline, candidate, max_cier_delta=0.5
        )
        self.assertIn("limit=0.5000", output)
        self.assertIn("CAFA-IVR release gate: PASS", output)

    def test_negative_cier_delta_passes(self):
        baseline = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,0.125\n"
        candidate = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,0.0\n"
        output = self._run_compare(baseline, candidate)
        self.assertIn("delta=-0.1250", output)
        self.assertIn("CAFA-IVR release gate: PASS", output)

    def test_nonfinite_cier_fails_closed(self):
        baseline = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,0.05\n"
        candidate = "condition,asr_ifr,ceer,cier\nOVERALL,0.10,0.02,nan\n"
        with self.assertRaises(SystemExit) as raised:
            self._run_compare(baseline, candidate)
        self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
