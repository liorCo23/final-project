"""
Automated tests for shared numerical failure presentation.
"""

import re
import subprocess
import tempfile
import unittest

from pathlib import Path


# ----------------------------------------------------------------------
# Resolve verification software paths
# ----------------------------------------------------------------------

VERIFY_DIR = Path(__file__).resolve().parents[1]

UTILITY_PATH = VERIFY_DIR / "present_failures.py"


# ----------------------------------------------------------------------
# Numerical failure report presentation tests
# ----------------------------------------------------------------------

class TestPresentFailures(unittest.TestCase):

    HEADER = (
        "vector\tlane\tinput\texpected\tactual\treason\n"
    )

    SAMPLE_RECORDS = (
        "3\t2\t3244\t3CDD\t3CDE\t+1 ULP\n"
        "5\t0\tA069\t3BEE\t3BEF\t+1 ULP\n"
        "5\t5\t8C60\t3BFF\t3C00\t+1 ULP\n"
    )


    def setUp(self):
        """Create an isolated numerical failure report."""

        self.temp_directory = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp_directory.cleanup)

        self.report_path = (
            Path(self.temp_directory.name) / "failures.tsv"
        )

        self.write_report(self.SAMPLE_RECORDS)


    def write_report(self, records):
        """Write a temporary failure report."""

        self.report_path.write_text(
            self.HEADER + records,
            encoding="utf-8"
        )


    def run_utility(self, *options, report=None, lanes=8):
        """Execute the independent presentation utility."""

        if report is None:

            report = self.report_path

        return subprocess.run(
            [
                "python3",
                str(UTILITY_PATH),
                str(report),
                "--lanes",
                str(lanes),
                *options
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=10
        )

    def test_default_display(self):
        """Verify default presentation of a small failure report."""

        result = self.run_utility()

        self.assertEqual(result.returncode, 0)

        self.assertIn("Failing vectors:      2", result.stdout)
        self.assertIn("Mismatching outputs:  3", result.stdout)
        self.assertIn("Displayed vectors:    2", result.stdout)
        self.assertIn("Omitted vectors:      0", result.stdout)

    def test_limited_vector_display(self):
        """Verify that the limit counts distinct failing vectors."""

        result = self.run_utility("--limit", "1")

        self.assertEqual(result.returncode, 0)

        self.assertIn("Displayed vectors:    1", result.stdout)
        self.assertIn("Omitted vectors:      1", result.stdout)

        self.assertRegex(result.stdout, r"(?m)^Vector 3$")
        self.assertNotRegex(result.stdout, r"(?m)^Vector 5$")

    def test_zero_display_limit(self):
        """Verify that zero suppresses individual failure records."""

        result = self.run_utility("--limit", "0")

        self.assertEqual(result.returncode, 0)

        self.assertIn("Displayed vectors:    0", result.stdout)
        self.assertIn("Mismatching outputs:  3", result.stdout)

        self.assertNotIn(
            "Detailed failing vectors:",
            result.stdout
        )

    def test_unlimited_display(self):
        """Verify presentation of every vector and failing lane."""

        result = self.run_utility("--limit", "all")

        self.assertEqual(result.returncode, 0)

        vector_records = re.findall(
            r"(?m)^Vector [0-9]+$",
            result.stdout
        )

        lane_records = re.findall(
            r"(?m)^\s+Lane [0-9]+ \|",
            result.stdout
        )

        self.assertEqual(len(vector_records), 2)
        self.assertEqual(len(lane_records), 3)

        self.assertIn("Input=3244", result.stdout)
        self.assertIn("Input=A069", result.stdout)
        self.assertIn("Input=8C60", result.stdout)

    def test_empty_failure_report(self):
        """Verify a valid header-only report with zero failures."""

        self.write_report("")

        result = self.run_utility()

        self.assertEqual(result.returncode, 0)

        self.assertIn("Failing vectors:      0", result.stdout)
        self.assertIn("Mismatching outputs:  0", result.stdout)

        self.assertIn(
            "PASS: No numerical failures detected",
            result.stdout
        )

    def test_invalid_failure_limits(self):
        """Verify rejection of invalid display-limit arguments."""

        invalid_limits = (
            "-1",
            "abc",
            "1.5",
            "ALL",
            "1000000000"
        )

        for limit in invalid_limits:

            with self.subTest(limit=limit):

                result = self.run_utility(
                    "--limit",
                    limit
                )

                self.assertEqual(result.returncode, 2)

                self.assertIn(
                    "Failure limit must be",
                    result.stderr
                )

    def test_invalid_header(self):
        """Verify rejection of an unexpected TSV header."""

        self.report_path.write_text(
            "input\tactual\n",
            encoding="utf-8"
        )

        result = self.run_utility()

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Unexpected failure report header",
            result.stderr
        )

    def test_malformed_record(self):
        """Verify rejection of a record with missing fields."""

        self.write_report(
            "3\t2\t3244\n"
        )

        result = self.run_utility()

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Malformed failure record",
            result.stderr
        )

    def test_duplicate_failure_record(self):
        """Verify rejection of duplicate vector-lane positions."""

        record = "3\t2\t3244\t3CDD\t3CDE\t+1 ULP\n"

        self.write_report(record + record)

        result = self.run_utility()

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Duplicate failure record",
            result.stderr
        )

    def test_invalid_indices(self):
        """Verify rejection of invalid vector and lane indices."""

        cases = [
            (0, 2, "Invalid vector index"),
            (-1, 2, "Invalid vector index"),
            (3, -1, "Invalid lane index"),
            (3, 8, "Invalid lane index"),
        ]

        for vector, lane, message in cases:

            with self.subTest(vector=vector, lane=lane):

                self.write_report(
                    f"{vector}\t{lane}\t3244\t"
                    "3CDD\t3CDE\t+1 ULP\n"
                )

                result = self.run_utility()

                self.assertEqual(result.returncode, 2)

                self.assertIn(message, result.stderr)

    def test_missing_report(self):
        """Verify rejection of a nonexistent failure report."""

        missing_path = (
            Path(self.temp_directory.name) / "missing.tsv"
        )

        result = self.run_utility(report=missing_path)

        self.assertEqual(result.returncode, 2)

        self.assertIn("ERROR:", result.stderr)

    def test_per_lane_failure_counts(self):
        """Verify accurate failure counts for every hardware lane."""

        result = self.run_utility()

        self.assertEqual(result.returncode, 0)

        expected_counts = [1, 0, 1, 0, 0, 1, 0, 0]

        for lane, count in enumerate(expected_counts):

            with self.subTest(lane=lane):

                self.assertIn(
                    f"Lane {lane}: {count}",
                    result.stdout
                )

# ----------------------------------------------------------------------
# Direct execution entry point
# ----------------------------------------------------------------------

if __name__ == "__main__":

    unittest.main()