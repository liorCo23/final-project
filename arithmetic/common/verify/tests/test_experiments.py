"""
Automated tests for shared arithmetic verification experiment management.
"""

import subprocess
import tempfile
import unittest

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor


# ======================================================================
# Experiment allocation tests
# ======================================================================

class TestExperimentAllocation(unittest.TestCase):
    """Validate sequential verification experiment allocation."""


    def setUp(self):
        """Create an isolated experiment allocation environment."""

        self.temp_directory = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp_directory.cleanup)

        self.build_directory = Path(
            self.temp_directory.name
        )

        self.library_path = (
            Path(__file__).resolve().parents[1]
            / "experiments.sh"
        )


    def allocate(
        self,
        unit_identifier="exp",
        build_directory=None
    ):
        """Execute the shared Bash experiment allocation function."""

        if build_directory is None:

            build_directory = self.build_directory

        return subprocess.run(
            [
                "bash",
                "-c",
                """
source "$1"

allocate_experiment_directory "$2" "$3"
""",
                "bash",
                str(self.library_path),
                str(build_directory),
                unit_identifier,
            ],
            capture_output=True,
            text=True,
            timeout=30
        )


    def allocate_successfully(self, unit_identifier="exp"):
        """Allocate an experiment and verify successful execution."""

        result = self.allocate(unit_identifier)

        self.assertEqual(
            result.returncode,
            0,
            msg=result.stderr
        )

        experiment_directory = Path(
            result.stdout.strip()
        )

        self.assertTrue(
            experiment_directory.is_dir()
        )

        self.assertEqual(
            experiment_directory.parent,
            self.build_directory.resolve()
        )

        return experiment_directory


    def read_sequence(self, unit_identifier="exp"):
        """Read the persistent experiment sequence."""

        sequence_path = (
            self.build_directory
            / f".{unit_identifier}_run_sequence"
        )

        return sequence_path.read_text(
            encoding="ascii"
        ).strip()


    # ------------------------------------------------------------------
    # Test 1: Sequential experiment numbering
    # ------------------------------------------------------------------

    def test_sequential_numbering(self):
        """Verify consecutive experiment identifier allocation."""

        allocated_names = []

        for sequence in range(1, 6):

            experiment = self.allocate_successfully()

            allocated_names.append(experiment.name)

        expected_names = [
            f"exp_run_{sequence:06d}"
            for sequence in range(1, 6)
        ]

        self.assertEqual(
            allocated_names,
            expected_names
        )

        self.assertEqual(
            self.read_sequence(),
            "000005"
        )


    # ------------------------------------------------------------------
    # Test 2: Independent arithmetic unit numbering
    # ------------------------------------------------------------------

    def test_independent_unit_numbering(self):
        """Verify independent sequences for different arithmetic units."""

        exp_first = self.allocate_successfully("exp")

        exp_second = self.allocate_successfully("exp")

        ln_first = self.allocate_successfully("ln")

        ln_second = self.allocate_successfully("ln")

        add_first = self.allocate_successfully("add")

        self.assertEqual(exp_first.name, "exp_run_000001")

        self.assertEqual(exp_second.name, "exp_run_000002")

        self.assertEqual(ln_first.name, "ln_run_000001")

        self.assertEqual(ln_second.name, "ln_run_000002")

        self.assertEqual(add_first.name, "add_run_000001")

        self.assertEqual(self.read_sequence("exp"), "000002")

        self.assertEqual(self.read_sequence("ln"), "000002")

        self.assertEqual(self.read_sequence("add"), "000001")


    # ------------------------------------------------------------------
    # Test 3: Preserve deleted experiment identifiers
    # ------------------------------------------------------------------

    def test_deleted_experiment_number_not_reused(self):
        """Verify that deleted experiment identifiers are not reused."""

        self.allocate_successfully()

        deleted_experiment = self.allocate_successfully()

        deleted_experiment.rmdir()

        next_experiment = self.allocate_successfully()

        self.assertEqual(
            next_experiment.name,
            "exp_run_000003"
        )

        self.assertEqual(
            self.read_sequence(),
            "000003"
        )


    # ------------------------------------------------------------------
    # Test 4: Preserve legacy randomly named experiments
    # ------------------------------------------------------------------

    def test_legacy_experiment_preservation(self):
        """Verify preservation of previous random experiment identifiers."""

        legacy_directory = (
            self.build_directory / "run_HVTly91c"
        )

        legacy_directory.mkdir()

        legacy_log = legacy_directory / "runner.log"

        legacy_log.write_text(
            "Original experiment diagnostics\n",
            encoding="utf-8"
        )

        experiment = self.allocate_successfully()

        self.assertEqual(
            experiment.name,
            "exp_run_000001"
        )

        self.assertTrue(
            legacy_directory.is_dir()
        )

        self.assertEqual(
            legacy_log.read_text(encoding="utf-8"),
            "Original experiment diagnostics\n"
        )


    # ------------------------------------------------------------------
    # Test 5: Recover numbering from existing experiment directories
    # ------------------------------------------------------------------

    def test_existing_higher_sequence(self):
        """Verify allocation beyond existing experiment identifiers."""

        self.allocate_successfully()

        existing_directory = (
            self.build_directory / "exp_run_000007"
        )

        existing_directory.mkdir()

        experiment = self.allocate_successfully()

        self.assertEqual(
            experiment.name,
            "exp_run_000008"
        )

        self.assertEqual(
            self.read_sequence(),
            "000008"
        )

        self.assertTrue(
            existing_directory.is_dir()
        )


    # ------------------------------------------------------------------
    # Test 6: Reject invalid arithmetic unit identifiers
    # ------------------------------------------------------------------

    def test_invalid_unit_identifier(self):
        """Verify rejection of malformed unit identifiers."""

        invalid_identifiers = (
            "",
            "EXP",
            "123exp",
            "../exp",
            "exp/ln",
            "exp unit",
            "exp-unit",
        )

        for identifier in invalid_identifiers:

            with self.subTest(identifier=identifier):

                result = self.allocate(identifier)

                self.assertEqual(
                    result.returncode,
                    2
                )

                self.assertIn(
                    "Invalid arithmetic unit identifier",
                    result.stderr
                )

        self.assertEqual(
            list(self.build_directory.iterdir()),
            []
        )


    # ------------------------------------------------------------------
    # Test 7: Reject corrupted persistent sequence metadata
    # ------------------------------------------------------------------

    def test_corrupted_sequence_counter(self):
        """Verify rejection of invalid sequence metadata."""

        sequence_path = (
            self.build_directory / ".exp_run_sequence"
        )

        sequence_path.write_text(
            "invalid_sequence\n",
            encoding="ascii"
        )

        result = self.allocate()

        self.assertEqual(
            result.returncode,
            2
        )

        self.assertIn(
            "Invalid persistent experiment sequence",
            result.stderr
        )

        self.assertEqual(
            sequence_path.read_text(encoding="ascii"),
            "invalid_sequence\n"
        )

        self.assertEqual(
            list(self.build_directory.glob("exp_run_*")),
            []
        )


    # ------------------------------------------------------------------
    # Test 8: Prevent experiment sequence capacity overflow
    # ------------------------------------------------------------------

    def test_sequence_capacity_exceeded(self):
        """Verify rejection of sequence numbers beyond six digits."""

        sequence_path = (
            self.build_directory / ".exp_run_sequence"
        )

        sequence_path.write_text(
            "999999\n",
            encoding="ascii"
        )

        result = self.allocate()

        self.assertEqual(
            result.returncode,
            2
        )

        self.assertIn(
            "Experiment sequence capacity exceeded",
            result.stderr
        )

        self.assertEqual(
            self.read_sequence(),
            "999999"
        )

        self.assertEqual(
            list(self.build_directory.glob("exp_run_*")),
            []
        )


    # ------------------------------------------------------------------
    # Test 9: Reject a missing build directory
    # ------------------------------------------------------------------

    def test_missing_build_directory(self):
        """Verify that an invalid build destination is rejected."""

        missing_directory = (
            self.build_directory / "nonexistent_directory"
        )

        result = self.allocate(
            build_directory=missing_directory
        )

        self.assertEqual(
            result.returncode,
            2
        )

        self.assertFalse(
            missing_directory.exists()
        )


    # ------------------------------------------------------------------
    # Test 10: Concurrent experiment allocation
    # ------------------------------------------------------------------

    def test_concurrent_allocation(self):
        """Verify unique allocation across concurrent executions."""

        experiment_count = 12

        with ThreadPoolExecutor(max_workers=6) as executor:

            results = list(
                executor.map(
                    lambda _: self.allocate(),
                    range(experiment_count)
                )
            )

        allocated_names = []

        for result in results:

            self.assertEqual(
                result.returncode,
                0,
                msg=result.stderr
            )

            experiment_directory = Path(
                result.stdout.strip()
            )

            self.assertTrue(
                experiment_directory.is_dir()
            )

            allocated_names.append(
                experiment_directory.name
            )

        expected_names = {
            f"exp_run_{sequence:06d}"
            for sequence in range(
                1,
                experiment_count + 1
            )
        }

        self.assertEqual(
            len(allocated_names),
            experiment_count
        )

        self.assertEqual(
            len(set(allocated_names)),
            experiment_count
        )

        self.assertEqual(
            set(allocated_names),
            expected_names
        )

        self.assertEqual(
            self.read_sequence(),
            f"{experiment_count:06d}"
        )


# ======================================================================
# Direct execution entry point
# ======================================================================

if __name__ == "__main__":

    unittest.main()