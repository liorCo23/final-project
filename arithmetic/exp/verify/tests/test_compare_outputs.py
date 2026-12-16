# Import Python's built-in unit testing framework.
import unittest

# Required for checking command-line argument exceptions.
import argparse

# Required for configuring the Python module search path.
import sys

# Platform-independent filesystem path handling.
from pathlib import Path

# Create isolated temporary files and directories for testing.
import tempfile

# Capture text output in memory instead of printing it to the terminal.
import io

# Temporarily redirect standard output during reporting tests.
from contextlib import redirect_stdout

# Execute the equivalence checker as an independent process
# and capture its exit code, stdout, and stderr.
import subprocess


# ----------------------------------------------------------------------
# Import the equivalence checker
# ----------------------------------------------------------------------

# Locate the parent verification directory containing compare_outputs.py.
#
# __file__ represents the path of this test script.
# resolve() converts it into an absolute path.
# parents[1] points to the verify/ directory.
VERIFY_DIR = Path(__file__).resolve().parents[1]

# Add the verification directory to Python's module search path.
# This allows us to import compare_outputs.py from the tests directory.
sys.path.insert(0, str(VERIFY_DIR))

# Import the equivalence checker functions being tested.
from compare_outputs import (
    positive_int,
    read_output_file,
    validate_output_file,
    compare_outputs,
    report_results
)


# ----------------------------------------------------------------------
# Unit tests for positive_int()
# ----------------------------------------------------------------------

class TestPositiveInt(unittest.TestCase):
    """
    Verify that positive_int() accepts valid positive integers
    and rejects invalid command-line argument values.
    """

    def test_positive_integer(self):
        """
        Verify that a valid positive integer is accepted.
        """

        result = positive_int("8")

        self.assertEqual(result, 8)

    def test_minimum_positive_integer(self):
        """
        Verify that 1, the smallest valid positive integer,
        is accepted.
        """

        result = positive_int("1")

        self.assertEqual(result, 1)

    def test_large_positive_integer(self):
        """
        Verify that a larger positive integer, such as our
        exhaustive EXP vector count, is accepted.
        """

        result = positive_int("8198")

        self.assertEqual(result, 8198)

    def test_zero(self):
        """
        Verify that zero is rejected.
        """

        with self.assertRaises(argparse.ArgumentTypeError):
            positive_int("0")

    def test_negative_integer(self):
        """
        Verify that negative integers are rejected.
        """

        with self.assertRaises(argparse.ArgumentTypeError):
            positive_int("-8")

    def test_non_integer_string(self):
        """
        Verify that non-numerical strings are rejected.
        """

        with self.assertRaises(argparse.ArgumentTypeError):
            positive_int("abc")

    def test_fractional_number(self):
        """
        Verify that fractional numbers are rejected because
        lane counts and vector counts must be integers.
        """

        with self.assertRaises(argparse.ArgumentTypeError):
            positive_int("8.5")

    def test_empty_string(self):
        """
        Verify that an empty argument is rejected.
        """

        with self.assertRaises(argparse.ArgumentTypeError):
            positive_int("")


# ----------------------------------------------------------------------
# Unit tests for read_output_file()
# ----------------------------------------------------------------------

class TestReadOutputFile(unittest.TestCase):
    """
    Verify hardware output file reading, cross-platform
    normalization, and file-reading error behavior.
    """

    def setUp(self):
        """
        Create an isolated temporary directory before each test.
        """

        # Create a temporary directory managed by Python.
        self.temp_dir = tempfile.TemporaryDirectory()

        # Convert the directory name into a Path object.
        self.temp_path = Path(self.temp_dir.name)

        # Define the output file used by the current test.
        self.file_path = self.temp_path / "actual.txt"

    def tearDown(self):
        """
        Remove the temporary directory and its contents
        after each test completes.
        """

        self.temp_dir.cleanup()

    def test_linux_line_endings(self):
        """
        Verify support for Linux LF line endings.
        """

        # Write raw bytes to explicitly control line endings.
        self.file_path.write_bytes(
            b"3C00 4170\n"
            b"35E3 4763\n"
        )

        result = read_output_file(self.file_path)

        expected = [
            ["3C00", "4170"],
            ["35E3", "4763"]
        ]

        self.assertEqual(result, expected)

    def test_windows_line_endings(self):
        """
        Verify support for Windows CRLF line endings.
        """

        self.file_path.write_bytes(
            b"3C00 4170\r\n"
            b"35E3 4763\r\n"
        )

        result = read_output_file(self.file_path)

        expected = [
            ["3C00", "4170"],
            ["35E3", "4763"]
        ]

        self.assertEqual(result, expected)

    def test_lowercase_hexadecimal(self):
        """
        Verify that lowercase hexadecimal encodings
        are converted to uppercase.
        """

        self.file_path.write_bytes(
            b"3c00 7e00\n"
        )

        result = read_output_file(self.file_path)

        expected = [
            ["3C00", "7E00"]
        ]

        self.assertEqual(result, expected)

    def test_mixed_case_hexadecimal(self):
        """
        Verify normalization of mixed-case hexadecimal
        encodings within the same output vector.
        """

        self.file_path.write_bytes(
            b"3c00 7E00 3bFf aBcD\n"
        )

        result = read_output_file(self.file_path)

        expected = [
            ["3C00", "7E00", "3BFF", "ABCD"]
        ]

        self.assertEqual(result, expected)

    def test_extra_whitespace(self):
        """
        Verify that leading, trailing, and repeated
        whitespace does not affect lane separation.
        """

        self.file_path.write_bytes(
            b"   3C00    4170\t35E3   \n"
        )

        result = read_output_file(self.file_path)

        expected = [
            ["3C00", "4170", "35E3"]
        ]

        self.assertEqual(result, expected)

    def test_empty_file(self):
        """
        Verify that an empty file produces an empty
        list of output vectors.
        """

        self.file_path.write_bytes(b"")

        result = read_output_file(self.file_path)

        self.assertEqual(result, [])

    def test_empty_line(self):
        """
        Verify that empty lines are preserved rather
        than silently removed during file reading.
        """

        self.file_path.write_bytes(
            b"3C00 4170\n"
            b"\n"
            b"35E3 4763\n"
        )

        result = read_output_file(self.file_path)

        expected = [
            ["3C00", "4170"],
            [],
            ["35E3", "4763"]
        ]

        self.assertEqual(result, expected)

    def test_missing_file(self):
        """
        Verify that attempting to read a nonexistent
        file raises FileNotFoundError.
        """

        # The file has not been created by setUp().
        with self.assertRaises(FileNotFoundError):
            read_output_file(self.file_path)

    def test_invalid_ascii_data(self):
        """
        Verify that non-ASCII file contents are rejected.
        """

        # 0xFF is outside the valid ASCII character range.
        self.file_path.write_bytes(b"3C00 \xff\n")

        with self.assertRaises(UnicodeDecodeError):
            read_output_file(self.file_path)


# ----------------------------------------------------------------------
# Unit tests for validate_output_file()
# ----------------------------------------------------------------------

class TestValidateOutputFile(unittest.TestCase):
    """
    Verify that the structural validator accepts valid hardware
    output datasets and rejects malformed vectors and encodings.
    """

    def setUp(self):
        """
        Define a common verification configuration before each test.
        """

        # The validator uses this path only in diagnostic messages.
        # No physical file needs to exist.
        self.file_path = Path("actual.txt")

        # Use a small dataset containing two vectors and two lanes.
        self.lanes = 2
        self.expected_vectors = 2

        # Define a valid, normalized reference dataset.
        self.valid_vectors = [
            ["3C00", "4170"],
            ["35E3", "4763"]
        ]

    def test_valid_vectors(self):
        """
        Verify that a correctly structured dataset is accepted.
        """

        result = validate_output_file(
            self.file_path,
            self.valid_vectors,
            self.lanes,
            self.expected_vectors
        )

        # Successful validation returns None.
        self.assertIsNone(result)

    def test_single_vector_single_lane(self):
        """
        Verify support for the smallest valid dataset.
        """

        vectors = [
            ["3C00"]
        ]

        result = validate_output_file(
            self.file_path,
            vectors,
            1,
            1
        )

        self.assertIsNone(result)

    def test_minimum_hex_encoding(self):
        """
        Verify that the minimum 16-bit encoding is accepted.
        """

        vectors = [
            ["0000"]
        ]

        result = validate_output_file(
            self.file_path,
            vectors,
            1,
            1
        )

        self.assertIsNone(result)

    def test_maximum_hex_encoding(self):
        """
        Verify that the maximum 16-bit encoding is accepted.
        """

        vectors = [
            ["FFFF"]
        ]

        result = validate_output_file(
            self.file_path,
            vectors,
            1,
            1
        )

        self.assertIsNone(result)

    def test_insufficient_vectors(self):
        """
        Verify that an incomplete output dataset is rejected.
        """

        vectors = [
            ["3C00", "4170"]
        ]

        with self.assertRaises(ValueError):
            validate_output_file(
                self.file_path,
                vectors,
                self.lanes,
                self.expected_vectors
            )

    def test_excess_vectors(self):
        """
        Verify that unexpected additional vectors are rejected.
        """

        vectors = [
            ["3C00", "4170"],
            ["35E3", "4763"],
            ["3055", "3E98"]
        ]

        with self.assertRaises(ValueError):
            validate_output_file(
                self.file_path,
                vectors,
                self.lanes,
                self.expected_vectors
            )

    def test_insufficient_lanes(self):
        """
        Verify that a vector containing too few lanes is rejected.
        """

        vectors = [
            ["3C00"],
            ["35E3", "4763"]
        ]

        with self.assertRaises(ValueError):
            validate_output_file(
                self.file_path,
                vectors,
                self.lanes,
                self.expected_vectors
            )

    def test_excess_lanes(self):
        """
        Verify that a vector containing extra lanes is rejected.
        """

        vectors = [
            ["3C00", "4170", "3055"],
            ["35E3", "4763"]
        ]

        with self.assertRaises(ValueError):
            validate_output_file(
                self.file_path,
                vectors,
                self.lanes,
                self.expected_vectors
            )

    def test_empty_vector(self):
        """
        Verify that an empty vector is rejected rather than ignored.
        """

        vectors = [
            [],
            ["35E3", "4763"]
        ]

        with self.assertRaises(ValueError):
            validate_output_file(
                self.file_path,
                vectors,
                self.lanes,
                self.expected_vectors
            )

    def test_incorrect_hex_width(self):
        """
        Verify that hexadecimal encodings shorter or longer
        than 16 bits are rejected.
        """

        invalid_encodings = ["3C0", "03C00"]

        # Test both invalid widths independently.
        for encoding in invalid_encodings:

            with self.subTest(encoding=encoding):

                vectors = [
                    [encoding, "4170"],
                    ["35E3", "4763"]
                ]

                with self.assertRaises(ValueError):
                    validate_output_file(
                        self.file_path,
                        vectors,
                        self.lanes,
                        self.expected_vectors
                    )

    def test_unknown_logic_state(self):
        """
        Verify that an unknown hardware logic state is rejected.
        """

        vectors = [
            ["3X00", "4170"],
            ["35E3", "4763"]
        ]

        with self.assertRaises(ValueError):
            validate_output_file(
                self.file_path,
                vectors,
                self.lanes,
                self.expected_vectors
            )

    def test_high_impedance_logic_state(self):
        """
        Verify that a high-impedance hardware logic state is rejected.
        """

        vectors = [
            ["3Z00", "4170"],
            ["35E3", "4763"]
        ]

        with self.assertRaises(ValueError):
            validate_output_file(
                self.file_path,
                vectors,
                self.lanes,
                self.expected_vectors
            )


# ----------------------------------------------------------------------
# Unit tests for compare_outputs()
# ----------------------------------------------------------------------

class TestCompareOutputs(unittest.TestCase):
    """
    Verify bit-exact hardware output comparison, mismatch detection,
    and accurate reporting of vector and lane indices.
    """

    def setUp(self):
        """
        Define a common baseline dataset before each test.
        """

        # Two output vectors, each containing two hardware lanes.
        self.baseline = [
            ["3C00", "4170"],
            ["35E3", "4763"]
        ]

    def test_identical_outputs(self):
        """
        Verify that identical datasets produce no mismatches.
        """

        candidate = [
            ["3C00", "4170"],
            ["35E3", "4763"]
        ]

        mismatches = compare_outputs(
            self.baseline,
            candidate
        )

        # An empty mismatch list indicates bit-exact equivalence.
        self.assertEqual(mismatches, [])

    def test_single_mismatch(self):
        """
        Verify detection and reporting of a single output mismatch.
        """

        candidate = [
            ["3C01", "4170"],
            ["35E3", "4763"]
        ]

        mismatches = compare_outputs(
            self.baseline,
            candidate
        )

        # Define the exact mismatch information expected.
        expected = [
            {
                "vector": 1,
                "lane": 0,
                "baseline": "3C00",
                "candidate": "3C01"
            }
        ]

        self.assertEqual(mismatches, expected)

    def test_multiple_mismatches(self):
        """
        Verify that multiple mismatches are recorded in
        vector and lane order.
        """

        candidate = [
            ["3C01", "4170"],
            ["35E4", "4764"]
        ]

        mismatches = compare_outputs(
            self.baseline,
            candidate
        )

        expected = [
            {
                "vector": 1,
                "lane": 0,
                "baseline": "3C00",
                "candidate": "3C01"
            },
            {
                "vector": 2,
                "lane": 0,
                "baseline": "35E3",
                "candidate": "35E4"
            },
            {
                "vector": 2,
                "lane": 1,
                "baseline": "4763",
                "candidate": "4764"
            }
        ]

        self.assertEqual(mismatches, expected)

    def test_all_outputs_different(self):
        """
        Verify that every output is reported when no
        corresponding encodings match.
        """

        candidate = [
            ["0000", "0000"],
            ["0000", "0000"]
        ]

        mismatches = compare_outputs(
            self.baseline,
            candidate
        )

        # Four output encodings exist in the baseline dataset.
        self.assertEqual(len(mismatches), 4)

    def test_last_lane_mismatch(self):
        """
        Verify correct indexing of the last lane in a vector.
        """

        candidate = [
            ["3C00", "4171"],
            ["35E3", "4763"]
        ]

        mismatches = compare_outputs(
            self.baseline,
            candidate
        )

        expected = [
            {
                "vector": 1,
                "lane": 1,
                "baseline": "4170",
                "candidate": "4171"
            }
        ]

        self.assertEqual(mismatches, expected)

    def test_last_vector_mismatch(self):
        """
        Verify correct indexing of the last vector.
        """

        candidate = [
            ["3C00", "4170"],
            ["35E4", "4763"]
        ]

        mismatches = compare_outputs(
            self.baseline,
            candidate
        )

        expected = [
            {
                "vector": 2,
                "lane": 0,
                "baseline": "35E3",
                "candidate": "35E4"
            }
        ]

        self.assertEqual(mismatches, expected)

    def test_different_nan_encodings(self):
        """
        Verify that different NaN bit patterns are treated
        as different hardware outputs.
        """

        baseline = [["7E00"]]
        candidate = [["7E01"]]

        mismatches = compare_outputs(
            baseline,
            candidate
        )

        expected = [
            {
                "vector": 1,
                "lane": 0,
                "baseline": "7E00",
                "candidate": "7E01"
            }
        ]

        self.assertEqual(mismatches, expected)

    def test_positive_and_negative_zero(self):
        """
        Verify that positive and negative zero are treated
        as different hardware output encodings.
        """

        baseline = [["0000"]]
        candidate = [["8000"]]

        mismatches = compare_outputs(
            baseline,
            candidate
        )

        expected = [
            {
                "vector": 1,
                "lane": 0,
                "baseline": "0000",
                "candidate": "8000"
            }
        ]

        self.assertEqual(mismatches, expected)


# ----------------------------------------------------------------------
# Unit tests for report_results()
# ----------------------------------------------------------------------

class TestReportResults(unittest.TestCase):
    """
    Verify equivalence statistics, formatted reporting,
    mismatch diagnostics, and output display limits.
    """

    def capture_report(self, num_vectors, num_lanes, mismatches):
        """
        Execute report_results() and capture its printed output.

        Args:
            num_vectors (int):
                Total number of output vectors.

            num_lanes (int):
                Number of hardware lanes per vector.

            mismatches (list[dict]):
                Detected hardware output mismatches.

        Returns:
            str: Complete formatted verification report.
        """

        # Create an in-memory text buffer.
        output_buffer = io.StringIO()

        # Temporarily redirect standard output into the buffer.
        # The original stdout is restored automatically when
        # execution leaves the context manager.
        with redirect_stdout(output_buffer):

            report_results(
                num_vectors,
                num_lanes,
                mismatches
            )

        # Retrieve the complete captured report as a string.
        return output_buffer.getvalue()

    def test_perfect_equivalence(self):
        """
        Verify reporting when all hardware outputs match.
        """

        # Two vectors, eight lanes, and zero mismatches.
        output = self.capture_report(
            2,
            8,
            []
        )

        self.assertIn(
            "100.000000%",
            output
        )

        self.assertIn(
            "PASS: Bit-exact output equivalence",
            output
        )

        self.assertNotIn(
            "FAIL:",
            output
        )

    def test_partial_equivalence(self):
        """
        Verify the equivalence percentage when some outputs differ.
        """

        mismatches = [
            {
                "vector": 1,
                "lane": 0,
                "baseline": "3C00",
                "candidate": "3C01"
            }
        ]

        # Fifteen matching outputs out of sixteen comparisons.
        output = self.capture_report(
            2,
            8,
            mismatches
        )

        self.assertIn(
            "93.750000%",
            output
        )

        self.assertIn(
            "FAIL: Hardware output differences detected",
            output
        )

    def test_zero_equivalence(self):
        """
        Verify reporting when every output encoding differs.
        """

        mismatches = [
            {
                "vector": 1,
                "lane": 0,
                "baseline": "3C00",
                "candidate": "0000"
            },
            {
                "vector": 1,
                "lane": 1,
                "baseline": "4170",
                "candidate": "0000"
            }
        ]

        # Both outputs differ, resulting in zero equivalence.
        output = self.capture_report(
            1,
            2,
            mismatches
        )

        self.assertIn(
            "Equivalence rate:    0.000000%",
            output
        )

        self.assertIn(
            "FAIL:",
            output
        )

    def test_comparison_counts(self):
        """
        Verify total, matching, and mismatching output counts.
        """

        mismatches = [
            {
                "vector": 1,
                "lane": 0,
                "baseline": "3C00",
                "candidate": "3C01"
            }
        ]

        output = self.capture_report(
            2,
            8,
            mismatches
        )

        self.assertIn(
            "Total comparisons:   16",
            output
        )

        self.assertIn(
            "Matching outputs:    15",
            output
        )

        self.assertIn(
            "Mismatching outputs: 1",
            output
        )

    def test_mismatch_details(self):
        """
        Verify that mismatch diagnostics contain the correct
        vector index, lane index, and output encodings.
        """

        mismatches = [
            {
                "vector": 2,
                "lane": 3,
                "baseline": "4763",
                "candidate": "4764"
            }
        ]

        output = self.capture_report(
            2,
            8,
            mismatches
        )

        expected_detail = (
            "Vector 2 | Lane 3 | "
            "Baseline=4763 | Candidate=4764"
        )

        self.assertIn(
            expected_detail,
            output
        )

    def test_mismatch_display_limit(self):
        """
        Verify that no more than ten individual mismatches
        are displayed in the report.
        """

        mismatches = []

        # Generate twelve mismatches across twelve vectors.
        for vector_index in range(1, 13):

            mismatch = {
                "vector": vector_index,
                "lane": 0,
                "baseline": "3C00",
                "candidate": "3C01"
            }

            mismatches.append(mismatch)

        output = self.capture_report(
            12,
            1,
            mismatches
        )

        # Each displayed mismatch begins with "Vector ".
        displayed_mismatches = output.count("Vector ")

        self.assertEqual(
            displayed_mismatches,
            10
        )

        # Verify that the first and tenth mismatches appear.
        self.assertIn("Vector 1 |", output)
        self.assertIn("Vector 10 |", output)

        # Verify that the remaining mismatches are not displayed.
        self.assertNotIn("Vector 11 |", output)
        self.assertNotIn("Vector 12 |", output)

    def test_additional_mismatch_notification(self):
        """
        Verify reporting of mismatches exceeding the display limit.
        """

        mismatches = []

        # Generate fifteen mismatches.
        for vector_index in range(1, 16):

            mismatch = {
                "vector": vector_index,
                "lane": 0,
                "baseline": "3C00",
                "candidate": "3C01"
            }

            mismatches.append(mismatch)

        output = self.capture_report(
            15,
            1,
            mismatches
        )

        # Fifteen total mismatches minus ten displayed mismatches
        # leaves five undisplayed mismatches.
        self.assertIn(
            "... 5 additional mismatches not displayed.",
            output
        )


# ----------------------------------------------------------------------
# Integration tests for the complete command-line interface
# ----------------------------------------------------------------------

class TestCLIIntegration(unittest.TestCase):
    """
    Verify the complete hardware output equivalence checker
    by executing it as an independent Python process.

    These tests validate the interaction between argument parsing,
    file reading, structural validation, bit-exact comparison,
    formatted reporting, and process exit-code handling.
    """

    def setUp(self):
        """
        Prepare an isolated verification environment before each test.
        """

        # Create a temporary directory for controlled test files.
        self.temp_dir = tempfile.TemporaryDirectory()

        # Convert the temporary directory into a Path object.
        self.temp_path = Path(self.temp_dir.name)

        # Locate the production equivalence checker.
        self.script_path = VERIFY_DIR / "compare_outputs.py"

        # Define separate baseline and candidate output files.
        self.baseline_path = self.temp_path / "baseline.txt"
        self.candidate_path = self.temp_path / "candidate.txt"

        # Define a valid dataset containing two vectors
        # with two hardware lanes per vector.
        self.valid_data = (
            b"3C00 4170\n"
            b"35E3 4763\n"
        )

        # Initialize both files with identical output encodings.
        self.baseline_path.write_bytes(self.valid_data)
        self.candidate_path.write_bytes(self.valid_data)

    def tearDown(self):
        """
        Remove all temporary test files after each test.
        """

        self.temp_dir.cleanup()

    def run_checker(self, additional_args):
        """
        Execute the equivalence checker as an independent process.

        Args:
            additional_args (list[str]):
                Command-line arguments supplied to the checker.

        Returns:
            subprocess.CompletedProcess:
                Object containing the process exit code,
                standard output, and standard error.
        """

        # Use the same Python interpreter that executes
        # the regression test suite.
        command = [
            sys.executable,
            str(self.script_path)
        ]

        # Append the arguments required by the current test.
        command.extend(additional_args)

        # Execute the checker and capture its output.
        #
        # check=False allows us to inspect nonzero exit codes
        # without subprocess raising an exception.
        #
        # timeout prevents a malfunctioning checker from
        # blocking the regression suite indefinitely.
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
            timeout=10
        )

        return result

    def run_default_comparison(self):
        """
        Execute the checker using the default two-vector,
        two-lane integration testing configuration.
        """

        return self.run_checker([
            str(self.baseline_path),
            str(self.candidate_path),
            "--lanes", "2",
            "--expected-vectors", "2"
        ])

    def test_identical_files(self):
        """
        Verify that identical hardware output files
        produce successful bit-exact equivalence.
        """

        result = self.run_default_comparison()

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "PASS: Bit-exact output equivalence",
            result.stdout
        )

        self.assertIn(
            "100.000000%",
            result.stdout
        )

        self.assertEqual(result.stderr, "")

    def test_different_file_formatting(self):
        """
        Verify that differences in capitalization, whitespace,
        and line endings do not affect bit-exact equivalence.
        """

        # Preserve the same hardware output encodings while
        # changing their textual representation.
        self.candidate_path.write_bytes(
            b"  3c00   4170\r\n"
            b"35e3\t4763  \r\n"
        )

        result = self.run_default_comparison()

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "100.000000%",
            result.stdout
        )

        self.assertEqual(result.stderr, "")

    def test_different_hardware_outputs(self):
        """
        Verify that structurally valid files containing different
        hardware output encodings produce exit code 1.
        """

        # Modify the first lane of the first vector.
        self.candidate_path.write_bytes(
            b"3C01 4170\n"
            b"35E3 4763\n"
        )

        result = self.run_default_comparison()

        self.assertEqual(result.returncode, 1)

        # Three matching outputs out of four comparisons.
        self.assertIn(
            "75.000000%",
            result.stdout
        )

        self.assertIn(
            "FAIL: Hardware output differences detected",
            result.stdout
        )

        self.assertIn(
            "Vector 1 | Lane 0 | Baseline=3C00 | Candidate=3C01",
            result.stdout
        )

        self.assertEqual(result.stderr, "")

    def test_incorrect_vector_count(self):
        """
        Verify that incomplete output files produce exit code 2.
        """

        # Write only one vector instead of two.
        self.candidate_path.write_bytes(
            b"3C00 4170\n"
        )

        result = self.run_default_comparison()

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Expected 2 vectors, but found 1",
            result.stderr
        )

        # Malformed files must not reach equivalence reporting.
        self.assertNotIn(
            "Hardware Output Equivalence Report",
            result.stdout
        )

    def test_incorrect_lane_count(self):
        """
        Verify that vectors containing an incorrect number
        of hardware lanes produce exit code 2.
        """

        # The first vector contains only one lane.
        self.candidate_path.write_bytes(
            b"3C00\n"
            b"35E3 4763\n"
        )

        result = self.run_default_comparison()

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Vector 1: Expected 2 lanes, but found 1",
            result.stderr
        )

        self.assertNotIn(
            "Hardware Output Equivalence Report",
            result.stdout
        )

    def test_invalid_hexadecimal_encoding(self):
        """
        Verify that unknown hardware logic states are rejected
        and produce exit code 2.
        """

        self.candidate_path.write_bytes(
            b"3X00 4170\n"
            b"35E3 4763\n"
        )

        result = self.run_default_comparison()

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Vector 1, Lane 0",
            result.stderr
        )

        self.assertIn(
            "Character 'X' is not hexadecimal",
            result.stderr
        )

        self.assertNotIn(
            "Hardware Output Equivalence Report",
            result.stdout
        )

    def test_missing_output_file(self):
        """
        Verify that a missing hardware output file
        produces exit code 2.
        """

        # Remove the candidate file before executing the checker.
        self.candidate_path.unlink()

        result = self.run_default_comparison()

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "ERROR:",
            result.stderr
        )

        self.assertIn(
            "candidate.txt",
            result.stderr
        )

        self.assertNotIn(
            "Hardware Output Equivalence Report",
            result.stdout
        )

    def test_invalid_numerical_argument(self):
        """
        Verify that invalid numerical CLI arguments
        are rejected with exit code 2.
        """

        result = self.run_checker([
            str(self.baseline_path),
            str(self.candidate_path),
            "--lanes", "-2",
            "--expected-vectors", "2"
        ])

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "must be a positive integer",
            result.stderr
        )

    def test_missing_required_argument(self):
        """
        Verify that omitting the mandatory expected-vector
        count produces exit code 2.
        """

        # Deliberately omit --expected-vectors.
        result = self.run_checker([
            str(self.baseline_path),
            str(self.candidate_path),
            "--lanes", "2"
        ])

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "--expected-vectors",
            result.stderr
        )

        self.assertIn(
            "required",
            result.stderr
        )

    def test_help_command(self):
        """
        Verify that the CLI help command completes successfully
        and displays the available arguments.
        """

        result = self.run_checker([
            "--help"
        ])

        self.assertEqual(result.returncode, 0)

        self.assertIn("usage:", result.stdout)
        self.assertIn("--lanes", result.stdout)
        self.assertIn("--expected-vectors", result.stdout)

        self.assertEqual(result.stderr, "")


# ----------------------------------------------------------------------
# Script entry point
# ----------------------------------------------------------------------

# Allow this test file to be executed directly.
if __name__ == "__main__":
    unittest.main()