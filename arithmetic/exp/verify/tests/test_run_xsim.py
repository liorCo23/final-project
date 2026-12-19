"""
Automated tests for the EXP XSim verification runner.

These tests validate individual Bash functions and command-line
behavior without executing the complete hardware simulation.

Each Bash test runs inside an isolated subprocess, allowing
the test framework to capture its output and exit status.
"""

import subprocess
import tempfile
import unittest

from pathlib import Path


# ----------------------------------------------------------------------
# Verification paths
# ----------------------------------------------------------------------

# Resolve the absolute path of the current Python test file.
TEST_FILE = Path(__file__).resolve()


# Identify the verification directory containing run_xsim.sh.
#
# parents[0] -> arithmetic/exp/verify/tests
# parents[1] -> arithmetic/exp/verify
VERIFY_DIR = TEST_FILE.parents[1]


# Construct the absolute path to the Bash verification runner.
RUNNER_PATH = VERIFY_DIR / "run_xsim.sh"


# ----------------------------------------------------------------------
# Shared Bash execution helper
# ----------------------------------------------------------------------

def run_bash(command, *arguments):
    """
    Source the verification runner and execute a Bash command
    inside an isolated subprocess.

    Return the completed process, including its standard output,
    standard error and exit code.
    """

    # Source the runner to make its functions and variables available
    # without executing the complete main verification pipeline.
    bash_script = (
        'source "$1"\n'
        'shift\n'
        + command
    )

    # Launch an independent Bash process.
    #
    # Using a separate process prevents changes to shell variables,
    # shell options and exit status from affecting the Python process.
    return subprocess.run(
        [
            "bash",
            "-c",
            bash_script,
            "test_run_xsim",
            str(RUNNER_PATH),
            *map(str, arguments)
        ],

        # Capture standard output and standard error separately.
        capture_output=True,

        # Return captured output as strings rather than raw bytes.
        text=True,

        # Preserve nonzero exit codes for explicit test assertions.
        check=False,

        # Prevent an unexpectedly hanging command from blocking
        # the entire unit testing suite.
        timeout=10
    )


# ----------------------------------------------------------------------
# Runner initialization and execution guard tests
# ----------------------------------------------------------------------

class TestRunnerInitialization(unittest.TestCase):
    """
    Verify that the Bash runner can be sourced successfully
    without executing the complete verification pipeline.
    """

    def test_runner_exists(self):
        """
        Verify that the verification runner exists at its
        expected location.
        """

        self.assertTrue(RUNNER_PATH.is_file())


    def test_source_without_execution(self):
        """
        Verify that sourcing the runner does not automatically
        execute the main verification pipeline.
        """

        result = run_bash('echo "RUNNER_SOURCED"')

        # Sourcing the runner must complete successfully.
        self.assertEqual(result.returncode, 0)

        # Only our explicitly requested command should produce output.
        self.assertEqual(result.stdout.strip(), "RUNNER_SOURCED")

        # No unexpected errors should be generated.
        self.assertEqual(result.stderr.strip(), "")


    def test_required_functions_available(self):
        """
        Verify that the main verification functions become
        available after sourcing the runner.
        """

        required_functions = [
            "main",
            "require_file",
            "extract_summary_value",
            "validate_exhaustive_summary",
            "validate_failure_report",
            "evaluate_verification_policy",
            "generate_verification_reports"
        ]

        # declare -F checks whether a Bash function is defined.
        result = run_bash(
            'for function_name in "$@"; do\n'
            '    declare -F "$function_name" || exit 2\n'
            'done\n',
            *required_functions
        )

        self.assertEqual(result.returncode, 0)

        # Convert the captured function names into a list.
        actual_functions = result.stdout.splitlines()

        # Verify that every required function was identified.
        self.assertEqual(actual_functions, required_functions)


# ----------------------------------------------------------------------
# Required file validation tests
# ----------------------------------------------------------------------

class TestRequireFile(unittest.TestCase):
    """
    Verify that require_file() correctly distinguishes between
    existing regular files and invalid file paths.
    """

    def setUp(self):
        """
        Create an isolated temporary directory before each test.

        Every test receives its own directory, preventing one
        test from affecting another test's files.
        """

        self.temp_dir = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp_dir.cleanup)

        self.test_dir = Path(self.temp_dir.name)


    def test_existing_repository_file(self):
        """
        Verify that an existing verification source file
        is successfully identified.
        """

        file_path = VERIFY_DIR / "analyze.py"

        result = run_bash(
            'require_file "$1"',
            file_path
        )

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "PASS: Required file found",
            result.stdout
        )


    def test_existing_temporary_file(self):
        """
        Verify that a regular file outside the repository
        is also accepted.
        """

        file_path = self.test_dir / "valid.txt"

        file_path.write_text(
            "Valid test contents\n",
            encoding="utf-8"
        )

        result = run_bash(
            'require_file "$1"',
            file_path
        )

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "PASS: Required file found",
            result.stdout
        )


    def test_missing_file(self):
        """
        Verify that a nonexistent file produces an
        infrastructure failure.
        """

        file_path = self.test_dir / "missing.txt"

        result = run_bash(
            'require_file "$1"',
            file_path
        )

        # Infrastructure failures must return exit code 2.
        self.assertEqual(result.returncode, 2)

        # Search both output streams for the diagnostic message.
        output = result.stdout + result.stderr

        self.assertIn(
            "Required file not found",
            output
        )


    def test_directory_instead_of_file(self):
        """
        Verify that an existing directory cannot satisfy
        a requirement for a regular file.
        """

        result = run_bash(
            'require_file "$1"',
            self.test_dir
        )

        self.assertEqual(result.returncode, 2)


    def test_file_path_containing_spaces(self):
        """
        Verify that file paths containing spaces are handled
        correctly by the Bash runner.
        """

        file_path = self.test_dir / "file with spaces.txt"

        file_path.write_text(
            "Valid test contents\n",
            encoding="utf-8"
        )

        result = run_bash(
            'require_file "$1"',
            file_path
        )

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            str(file_path),
            result.stdout
        )


# ----------------------------------------------------------------------
# Simulation summary extraction tests
# ----------------------------------------------------------------------

class TestExtractSummaryValue(unittest.TestCase):
    """
    Verify extraction of integer summary values from
    synthetic simulation log files.

    Synthetic logs allow us to test the extraction function
    without running Vivado or modifying real simulation logs.
    """

    def setUp(self):
        """
        Create an isolated directory and define a temporary
        simulation log path before each test.
        """

        self.temp_dir = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp_dir.cleanup)

        self.test_dir = Path(self.temp_dir.name)

        self.log_path = self.test_dir / "simulation.log"


    def test_valid_summary_value(self):
        """
        Verify extraction of a valid integer summary value.
        """

        self.log_path.write_text(
            "Strict matches: 63789\n",
            encoding="utf-8"
        )

        result = run_bash(
            'extract_summary_value "$1" "$2"',
            self.log_path,
            "Strict matches"
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            result.stdout.strip(),
            "63789"
        )


    def test_zero_summary_value(self):
        """
        Verify that zero is accepted as a valid summary value.

        Zero is particularly important because successful
        equivalence verification should report zero mismatches.
        """

        self.log_path.write_text(
            "Strict mismatches: 0\n",
            encoding="utf-8"
        )

        result = run_bash(
            'extract_summary_value "$1" "$2"',
            self.log_path,
            "Strict mismatches"
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            result.stdout.strip(),
            "0"
        )


    def test_summary_with_multiple_fields(self):
        """
        Verify that the requested summary field is extracted
        correctly when other numerical fields are present.
        """

        self.log_path.write_text(
            "Test vectors:      8198\n"
            "Lane comparisons:  65584\n"
            "Strict matches:    63789\n"
            "Strict mismatches: 1795\n",
            encoding="utf-8"
        )

        result = run_bash(
            'extract_summary_value "$1" "$2"',
            self.log_path,
            "Strict mismatches"
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            result.stdout.strip(),
            "1795"
        )


    def test_missing_summary_field(self):
        """
        Verify that a missing required summary field is
        classified as an infrastructure failure.
        """

        self.log_path.write_text(
            "Test vectors: 8198\n"
            "Strict matches: 63789\n",
            encoding="utf-8"
        )

        result = run_bash(
            'extract_summary_value "$1" "$2"',
            self.log_path,
            "Strict mismatches"
        )

        self.assertEqual(result.returncode, 2)


# ----------------------------------------------------------------------
# Command-line argument parsing tests
# ----------------------------------------------------------------------

class TestRunnerArguments(unittest.TestCase):
    """
    Verify command-line argument parsing, verification mode
    selection, help handling and invalid argument rejection.

    Only the argument parser is executed. The complete hardware
    verification pipeline is never launched by these tests.
    """

    def parse_runner_arguments(self, *arguments):
        """
        Execute the Bash argument parser with the supplied arguments.

        If parsing completes normally, print the selected
        verification mode so that Python can validate it.

        If parsing terminates the Bash process, the following
        printf command will not be executed.
        """

        return run_bash(
            'parse_arguments "$@"\n'
            'printf "SELECTED_MODE=%s\\n" "$VERIFICATION_MODE"',
            *arguments
        )


    def test_default_mode(self):
        """
        Verify that strict verification is selected when
        no command-line arguments are provided.
        """

        result = self.parse_runner_arguments()

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "SELECTED_MODE=strict",
            result.stdout
        )


    def test_explicit_strict_mode(self):
        """
        Verify explicit selection of strict verification mode.
        """

        result = self.parse_runner_arguments(
            "--mode",
            "strict"
        )

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "SELECTED_MODE=strict",
            result.stdout
        )


    def test_explicit_regression_mode(self):
        """
        Verify explicit selection of regression verification mode.
        """

        result = self.parse_runner_arguments(
            "--mode",
            "regression"
        )

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "SELECTED_MODE=regression",
            result.stdout
        )


    def test_help_exit_code(self):
        """
        Verify that requesting help completes successfully.
        """

        result = self.parse_runner_arguments("--help")

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "Usage:",
            result.stdout
        )


    def test_help_documents_supported_modes(self):
        """
        Verify that the help message documents the supported
        verification modes and exit-code interface.
        """

        result = self.parse_runner_arguments("--help")

        self.assertEqual(result.returncode, 0)

        self.assertIn("strict", result.stdout)

        self.assertIn("regression", result.stdout)

        self.assertIn("Default mode:", result.stdout)

        self.assertIn("Exit codes:", result.stdout)


    def test_help_terminates_argument_processing(self):
        """
        Verify that requesting help terminates execution before
        any subsequent verification commands can be executed.
        """

        result = self.parse_runner_arguments("--help")

        self.assertEqual(result.returncode, 0)

        # The parser must terminate the Bash process after
        # displaying the requested help information.
        self.assertNotIn(
            "SELECTED_MODE=",
            result.stdout
        )


    def test_unsupported_verification_mode(self):
        """
        Verify rejection of an unsupported verification mode.
        """

        result = self.parse_runner_arguments(
            "--mode",
            "invalid"
        )

        self.assertEqual(result.returncode, 2)

        output = result.stdout + result.stderr

        self.assertIn(
            "Unsupported verification mode",
            output
        )


    def test_missing_mode_value(self):
        """
        Verify rejection of --mode when no verification
        mode value follows it.
        """

        result = self.parse_runner_arguments("--mode")

        self.assertEqual(result.returncode, 2)

        output = result.stdout + result.stderr

        self.assertIn(
            "Missing verification mode",
            output
        )


    def test_unknown_argument(self):
        """
        Verify rejection of an unsupported command-line option.
        """

        result = self.parse_runner_arguments("--unknown")

        self.assertEqual(result.returncode, 2)

        output = result.stdout + result.stderr

        self.assertIn(
            "Unknown command-line argument",
            output
        )


    def test_conflicting_duplicate_modes(self):
        """
        Verify rejection of multiple conflicting verification
        mode specifications.
        """

        result = self.parse_runner_arguments(
            "--mode",
            "strict",
            "--mode",
            "regression"
        )

        self.assertEqual(result.returncode, 2)

        output = result.stdout + result.stderr

        self.assertIn(
            "Verification mode specified more than once",
            output
        )


    def test_identical_duplicate_modes(self):
        """
        Verify that duplicate mode specifications are rejected
        even when both specify the same verification mode.
        """

        result = self.parse_runner_arguments(
            "--mode",
            "strict",
            "--mode",
            "strict"
        )

        self.assertEqual(result.returncode, 2)

        output = result.stdout + result.stderr

        self.assertIn(
            "Verification mode specified more than once",
            output
        )


    def test_unexpected_positional_argument(self):
        """
        Verify rejection of unexpected positional arguments,
        since the runner does not support positional inputs.
        """

        result = self.parse_runner_arguments(
            "unexpected_argument"
        )

        self.assertEqual(result.returncode, 2)

        output = result.stdout + result.stderr

        self.assertIn(
            "Unknown command-line argument",
            output
        )


# ----------------------------------------------------------------------
# Numerical accuracy metric extraction tests
# ----------------------------------------------------------------------

class TestExtractAnalysisMetric(unittest.TestCase):
    """
    Verify extraction and validation of numerical accuracy
    statistics from the Python analysis log.

    Synthetic analysis logs are used to test both valid and
    intentionally corrupted numerical metric records.
    """

    def setUp(self):
        """
        Create an isolated temporary directory and define
        the analysis log path before each individual test.
        """

        self.temp_dir = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp_dir.cleanup)

        self.test_dir = Path(self.temp_dir.name)

        self.log_path = self.test_dir / "analysis.log"


    def extract_metric(self, log_contents, metric_name):
        """
        Write synthetic analysis results into a temporary log
        and execute the requested metric extraction function.

        Return the subprocess result for subsequent assertions.
        """

        self.log_path.write_text(
            log_contents,
            encoding="utf-8"
        )

        return run_bash(
            'extract_analysis_metric "$1" "$2"',
            self.log_path,
            metric_name
        )


    def assert_invalid_metric(
        self,
        log_contents,
        metric_name,
        expected_error
    ):
        """
        Verify that invalid numerical metrics produce an
        infrastructure failure and the expected diagnostic.

        This helper centralizes assertions shared by the
        negative numerical metric tests.
        """

        result = self.extract_metric(
            log_contents,
            metric_name
        )

        # Invalid analysis data must be classified as an
        # infrastructure failure rather than a numerical mismatch.
        self.assertEqual(result.returncode, 2)

        # The diagnostic may originate from either Bash
        # or the embedded Python validation code.
        output = result.stdout + result.stderr

        self.assertIn(expected_error, output)


    def test_valid_ulp_metric(self):
        """
        Verify extraction of valid ULP accuracy statistics.
        """

        result = self.extract_metric(
            "ULP: n=50610 max=1 mean=0.03546729895\n",
            "ULP"
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            result.stdout.strip(),
            "50610 1 0.03546729895"
        )


    def test_valid_absolute_metric(self):
        """
        Verify extraction of absolute error statistics
        from a log containing multiple metric records.
        """

        result = self.extract_metric(
            "ULP: n=50610 max=1 mean=0.03546729895\n"
            "absolute: n=50610 max=32 mean=0.004935744044\n"
            "relative: n=38401 max=0.007407407407 "
            "mean=2.667599682e-05\n",
            "absolute"
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            result.stdout.strip(),
            "50610 32 0.004935744044"
        )


    def test_valid_relative_metric(self):
        """
        Verify support for small numerical error values
        represented using scientific notation.
        """

        result = self.extract_metric(
            "relative: n=38401 max=0.007407407407 "
            "mean=2.667599682e-05\n",
            "relative"
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            result.stdout.strip(),
            "38401 0.007407407407 2.667599682e-05"
        )


    def test_maximum_sample_count(self):
        """
        Verify that the maximum permitted sample count,
        corresponding to all 65584 output comparisons,
        is accepted.
        """

        result = self.extract_metric(
            "ULP: n=65584 max=1 mean=0.5\n",
            "ULP"
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            result.stdout.strip(),
            "65584 1 0.5"
        )


    def test_zero_error_statistics(self):
        """
        Verify that zero maximum and mean errors are accepted.

        These values represent perfect numerical agreement
        within the evaluated sample population.
        """

        result = self.extract_metric(
            "ULP: n=50610 max=0 mean=0\n",
            "ULP"
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            result.stdout.strip(),
            "50610 0 0"
        )


    def test_missing_metric_record(self):
        """
        Verify rejection of a log that does not contain
        the requested numerical metric.
        """

        self.assert_invalid_metric(
            "absolute: n=50610 max=32 mean=0.004935744044\n",
            "ULP",
            "Expected one metric record for ULP"
        )


    def test_malformed_metric_record(self):
        """
        Verify rejection of a metric record that does not
        contain all required numerical fields.
        """

        self.assert_invalid_metric(
            "ULP: n=50610 max=1\n",
            "ULP",
            "Malformed numerical metric"
        )


    def test_duplicate_metric_records(self):
        """
        Verify rejection of duplicate metric records.

        Duplicate records create ambiguity regarding
        which numerical result belongs to the experiment.
        """

        self.assert_invalid_metric(
            "ULP: n=50610 max=1 mean=0.03546729895\n"
            "ULP: n=50610 max=1 mean=0.03546729895\n",
            "ULP",
            "Expected one metric record for ULP"
        )


    def test_missing_analysis_log(self):
        """
        Verify rejection of a nonexistent numerical
        analysis log.
        """

        missing_log = self.test_dir / "missing.log"

        result = run_bash(
            'extract_analysis_metric "$1" "$2"',
            missing_log,
            "ULP"
        )

        self.assertEqual(result.returncode, 2)

        output = result.stdout + result.stderr

        self.assertIn("ERROR:", output)


    def test_zero_sample_count(self):
        """
        Verify rejection of numerical statistics calculated
        from an empty sample population.
        """

        self.assert_invalid_metric(
            "ULP: n=0 max=0 mean=0\n",
            "ULP",
            "Invalid metric sample count"
        )


    def test_excessive_sample_count(self):
        """
        Verify that the reported sample count cannot exceed
        the total number of hardware output comparisons.
        """

        self.assert_invalid_metric(
            "ULP: n=65585 max=1 mean=0.5\n",
            "ULP",
            "Invalid metric sample count"
        )


    def test_negative_maximum_error(self):
        """
        Verify rejection of negative maximum error values.

        Error magnitudes cannot be negative.
        """

        self.assert_invalid_metric(
            "ULP: n=50610 max=-1 mean=0\n",
            "ULP",
            "Negative numerical metric"
        )


    def test_negative_mean_error(self):
        """
        Verify rejection of negative mean error values.
        """

        self.assert_invalid_metric(
            "absolute: n=50610 max=32 mean=-0.5\n",
            "absolute",
            "Negative numerical metric"
        )


    def test_nonfinite_metric_values(self):
        """
        Verify rejection of NaN, positive infinity and
        negative infinity in numerical error statistics.

        Test each invalid value in both the maximum
        and mean fields.
        """

        invalid_values = [
            "nan",
            "inf",
            "-inf"
        ]

        for invalid_value in invalid_values:

            # Test the invalid value in the maximum field.
            with self.subTest(
                field="maximum",
                value=invalid_value
            ):

                self.assert_invalid_metric(
                    f"absolute: n=50610 "
                    f"max={invalid_value} mean=0\n",
                    "absolute",
                    "Non-finite numerical metric"
                )

            # Test the invalid value in the mean field.
            with self.subTest(
                field="mean",
                value=invalid_value
            ):

                self.assert_invalid_metric(
                    f"absolute: n=50610 "
                    f"max=32 mean={invalid_value}\n",
                    "absolute",
                    "Non-finite numerical metric"
                )


    def test_mean_exceeds_maximum(self):
        """
        Verify rejection of mathematically inconsistent
        statistics where the mean exceeds the maximum.
        """

        self.assert_invalid_metric(
            "relative: n=100 max=0.5 mean=0.75\n",
            "relative",
            "Mean exceeds maximum"
        )


    def test_fractional_maximum_ulp_distance(self):
        """
        Verify rejection of fractional maximum ULP distances.

        The current analyzer measures ULP distance as the
        integer distance between FP16 encodings.
        """

        self.assert_invalid_metric(
            "ULP: n=50610 max=1.5 mean=0.5\n",
            "ULP",
            "Maximum ULP distance is not an integer"
        )


# ----------------------------------------------------------------------
# Python test execution entry point
# ----------------------------------------------------------------------

if __name__ == "__main__":
    unittest.main()