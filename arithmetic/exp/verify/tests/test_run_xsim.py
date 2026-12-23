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
        Execute the argument parser and report the selected
        verification configuration without running simulation.
        """

        return run_bash(
            'parse_arguments "$@"\n'
            'printf "SELECTED_MODE=%s\\n" "$VERIFICATION_MODE"\n'
            'printf "SELECTED_VERBOSITY=%s\\n" "$VERBOSITY"\n'
            'printf "SELECTED_FAILURE_LIMIT=%s\\n" '
            '"$FAILURE_DISPLAY_LIMIT"',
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

    def test_default_verbosity(self):
        """
        Verify that normal verbosity is selected by default.
        """

        result = self.parse_runner_arguments()

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "SELECTED_VERBOSITY=normal",
            result.stdout
        )

    def test_supported_verbosity_levels(self):
        """
        Verify acceptance of all supported verbosity levels.
        """

        for verbosity in ("quiet", "normal", "verbose"):

            with self.subTest(verbosity=verbosity):

                result = self.parse_runner_arguments(
                    "--verbosity",
                    verbosity
                )

                self.assertEqual(result.returncode, 0)

                self.assertIn(
                    f"SELECTED_VERBOSITY={verbosity}",
                    result.stdout
                )

                self.assertIn(
                    "SELECTED_MODE=strict",
                    result.stdout
                )

    def test_independent_mode_and_verbosity(self):
        """
        Verify that verification mode and terminal verbosity
        are independent of each other and argument ordering.
        """

        for mode in ("strict", "regression"):

            for verbosity in ("quiet", "normal", "verbose"):

                argument_orders = (
                    (
                        "--mode", mode,
                        "--verbosity", verbosity
                    ),
                    (
                        "--verbosity", verbosity,
                        "--mode", mode
                    )
                )

                for arguments in argument_orders:

                    with self.subTest(arguments=arguments):

                        result = self.parse_runner_arguments(
                            *arguments
                        )

                        self.assertEqual(
                            result.returncode,
                            0
                        )

                        self.assertIn(
                            f"SELECTED_MODE={mode}",
                            result.stdout
                        )

                        self.assertIn(
                            f"SELECTED_VERBOSITY={verbosity}",
                            result.stdout
                        )


    def test_unsupported_verbosity(self):
        """
        Verify rejection of unsupported verbosity levels.
        """

        result = self.parse_runner_arguments(
            "--verbosity",
            "invalid"
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Unsupported verbosity level",
            result.stderr
        )

    def test_unsupported_verbosity(self):
        """
        Verify rejection of unsupported verbosity levels.
        """

        result = self.parse_runner_arguments(
            "--verbosity",
            "invalid"
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Unsupported verbosity level",
            result.stderr
        )

    def test_missing_verbosity_value(self):
        """
        Verify rejection of --verbosity when no value
        follows the command-line option.
        """

        result = self.parse_runner_arguments(
            "--verbosity"
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Missing verbosity level",
            result.stderr
        )

    def test_duplicate_verbosity(self):
        """
        Verify rejection of identical and conflicting
        duplicate verbosity selections.
        """

        duplicate_values = (
            ("quiet", "quiet"),
            ("quiet", "verbose"),
            ("normal", "verbose")
        )

        for first, second in duplicate_values:

            with self.subTest(
                first=first,
                second=second
            ):

                result = self.parse_runner_arguments(
                    "--verbosity",
                    first,
                    "--verbosity",
                    second
                )

                self.assertEqual(result.returncode, 2)

                self.assertIn(
                    "Verbosity specified more than once",
                    result.stderr
                )

    def test_help_documents_verbosity(self):
        """
        Verify that the help message documents the verbosity
        option and all supported verbosity levels.
        """

        result = self.parse_runner_arguments(
            "--help"
        )

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "--verbosity LEVEL",
            result.stdout
        )

        self.assertIn("quiet", result.stdout)

        self.assertIn("normal", result.stdout)

        self.assertIn("verbose", result.stdout)

        self.assertIn(
            "Default verbosity:",
            result.stdout
        )

        self.assertNotIn(
            "SELECTED_VERBOSITY=",
            result.stdout
        )

    def test_default_failure_limit(self):
        """Verify the normal-mode default failure limit."""

        result = self.parse_runner_arguments()

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "SELECTED_FAILURE_LIMIT=20",
            result.stdout
        )


    def test_verbose_default_failure_limit(self):
        """Verify that verbose mode defaults to all failures."""

        result = self.parse_runner_arguments(
            "--verbosity", "verbose"
        )

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "SELECTED_FAILURE_LIMIT=all",
            result.stdout
        )


    def test_supported_failure_limits(self):
        """Verify acceptance of all supported limit types."""

        for limit in ("0", "1", "5", "20", "100", "all"):

            with self.subTest(limit=limit):

                result = self.parse_runner_arguments(
                    "--failure-limit", limit
                )

                self.assertEqual(result.returncode, 0)

                self.assertIn(
                    f"SELECTED_FAILURE_LIMIT={limit}",
                    result.stdout
                )


    def test_failure_limit_argument_order(self):
        """Verify explicit limits override the verbose default."""

        orders = (
            (
                "--verbosity", "verbose",
                "--failure-limit", "5"
            ),
            (
                "--failure-limit", "5",
                "--verbosity", "verbose"
            )
        )

        for arguments in orders:

            with self.subTest(arguments=arguments):

                result = self.parse_runner_arguments(
                    *arguments
                )

                self.assertEqual(result.returncode, 0)

                self.assertIn(
                    "SELECTED_FAILURE_LIMIT=5",
                    result.stdout
                )


    def test_invalid_failure_limit(self):
        """Verify rejection of unsupported limit values."""

        for limit in ("-1", "abc", "1.5", "1000000000"):

            with self.subTest(limit=limit):

                result = self.parse_runner_arguments(
                    "--failure-limit", limit
                )

                self.assertEqual(result.returncode, 2)

                self.assertIn(
                    "Unsupported failure display limit",
                    result.stderr
                )


    def test_missing_failure_limit(self):
        """Verify rejection of an option with no limit value."""

        result = self.parse_runner_arguments(
            "--failure-limit"
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Missing failure display limit",
            result.stderr
        )


    def test_duplicate_failure_limit(self):
        """Verify rejection of duplicate failure limits."""

        for second in ("5", "all"):

            with self.subTest(second=second):

                result = self.parse_runner_arguments(
                    "--failure-limit", "5",
                    "--failure-limit", second
                )

                self.assertEqual(result.returncode, 2)

                self.assertIn(
                    "Failure display limit specified more than once",
                    result.stderr
                )


    def test_help_documents_failure_limit(self):
        """Verify the new option is documented."""

        result = self.parse_runner_arguments("--help")

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "--failure-limit LIMIT",
            result.stdout
        )

        self.assertNotIn(
            "SELECTED_FAILURE_LIMIT=",
            result.stdout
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
# Verification runner termination and exit-code normalization tests
# ----------------------------------------------------------------------

class TestRunnerTermination(unittest.TestCase):
    """
    Verify the distinction between intentional verification
    results and unexpected infrastructure failures.
    """

    def setUp(self):
        """Create an isolated diagnostic log directory."""

        self.temp_directory = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp_directory.cleanup)

        self.log_directory = Path(
            self.temp_directory.name
        )


    def run_termination(self, commands):
        """Initialize runner logging and execute termination commands."""

        return run_bash(
            'TMPDIR="$1"\n'
            'initialize_runner_logging\n'
            + commands,
            str(self.log_directory)
        )


    def read_runner_log(self):
        """Read the diagnostic log produced by the isolated test."""

        logs = list(
            self.log_directory.glob("exp_xsim_*.log")
        )

        self.assertEqual(len(logs), 1)

        return logs[0].read_text(
            encoding="utf-8"
        )

    def test_intentional_verification_success(self):
        """Verify preservation of a successful verification exit."""

        result = self.run_termination(
            """
FINAL_EXIT_CODE=0

RUNNER_POLICY_EXIT_AUTHORIZED=1

exit "$FINAL_EXIT_CODE"
"""
        )

        self.assertEqual(result.returncode, 0)

        self.assertNotIn(
            "Infrastructure failure detected",
            result.stderr
        )


    def test_intentional_verification_failure(self):
        """Verify preservation of a verification policy failure."""

        result = self.run_termination(
            """
FINAL_EXIT_CODE=1

RUNNER_POLICY_EXIT_AUTHORIZED=1

exit "$FINAL_EXIT_CODE"
"""
        )

        self.assertEqual(result.returncode, 1)

        self.assertNotIn(
            "Infrastructure failure detected",
            result.stderr
        )


    def test_unexpected_command_failure(self):
        """Verify normalization of an unexpected command failure."""

        result = self.run_termination(
            """
run_logged_stage \
    "Unexpected command failure" \
    "$RUNNER_LOG_FILE" \
    false
"""
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "[FAIL] Unexpected command failure",
            result.stderr
        )

        self.assertIn(
            "Original exit code: 1",
            result.stderr
        )

        self.assertIn(
            "Runner exit code:   2",
            result.stderr
        )


    def test_undefined_variable_failure(self):
        """Verify normalization of an unbound variable failure."""

        result = self.run_termination(
            """
unset UNDEFINED_EXAMPLE_VARIABLE

example_stage() {

    echo "$UNDEFINED_EXAMPLE_VARIABLE"

}

run_logged_stage \
    "Undefined variable test" \
    "$RUNNER_LOG_FILE" \
    example_stage
"""
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "UNDEFINED_EXAMPLE_VARIABLE: unbound variable",
            result.stderr
        )

        self.assertIn(
            "Original exit code: 1",
            result.stderr
        )


    def test_explicit_infrastructure_failure(self):
        """Verify preservation of an explicit infrastructure failure."""

        result = self.run_termination(
            """
run_logged_stage \
    "Required file validation" \
    "$RUNNER_LOG_FILE" \
    require_file "/nonexistent/example_file.txt"
"""
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Required file not found",
            result.stderr
        )

        self.assertIn(
            "Original exit code: 2",
            result.stderr
        )

        self.assertIn(
            "Runner exit code:   2",
            result.stderr
        )


    def test_premature_successful_termination(self):
        """
        Verify that an unexpected exit zero cannot falsely
        indicate successful hardware verification.
        """

        result = self.run_termination(
            """
exit 0
"""
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Original exit code: 0",
            result.stderr
        )

        self.assertIn(
            "Infrastructure failure detected",
            result.stderr
        )


    def test_inconsistent_authorized_exit_code(self):
        """
        Verify rejection of an authorized exit code that
        contradicts the evaluated verification result.
        """

        result = self.run_termination(
            """
FINAL_EXIT_CODE=1

RUNNER_POLICY_EXIT_AUTHORIZED=1

exit 0
"""
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Infrastructure failure detected",
            result.stderr
        )


    def test_persistent_failure_classification(self):
        """
        Verify that infrastructure failure normalization
        is preserved inside the consolidated diagnostic log.
        """

        result = self.run_termination(
            """
run_logged_stage \
    "Unexpected failure" \
    "$RUNNER_LOG_FILE" \
    false
"""
        )

        self.assertEqual(result.returncode, 2)

        log_content = self.read_runner_log()

        self.assertIn(
            "Infrastructure failure: original exit code 1; "
            "runner exit code 2",
            log_content
        )


class TestInternalLogCleanup(unittest.TestCase):
    """Test safe removal of redundant internal verification logs."""

    EXPECTED_LOGS = (
        "xvhdl.log",
        "xvlog.log",
        "xelab_tb_exp_fp16.log",
        "xelab_tb_exp_fp16x8.log",
        "xelab_tb_exp_fp16x8_vectors.log",
        "xsim_tb_exp_fp16.log",
        "xsim_tb_exp_fp16x8.log",
        "xsim_tb_exp_fp16x8_vectors.log",
        "analysis.log",
        "equivalence.log",
    )


    def setUp(self):
        """Create an isolated artificial verification workspace."""

        self.temp_directory = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp_directory.cleanup)

        self.test_root = Path(self.temp_directory.name)

        self.workspace_dir = self.test_root / "workspace"

        self.internal_log_dir = self.workspace_dir / "logs"

        self.runner_log_file = self.test_root / "runner.log"

        self.runner_path = (
            Path(__file__).resolve().parents[1] / "run_xsim.sh"
        )

        self.internal_log_dir.mkdir(parents=True)


        # Generate artificial internal diagnostic logs.
        for log_name in self.EXPECTED_LOGS:

            log_path = self.internal_log_dir / log_name

            log_path.write_text(
                f"Diagnostic content: {log_name}\n",
                encoding="utf-8"
            )


        # Generate a complete consolidated log.
        self.create_consolidated_log()


    def create_consolidated_log(self, excluded_logs=()):
        """Consolidate internal diagnostics, optionally excluding logs."""

        consolidated_content = ""

        for log_name in self.EXPECTED_LOGS:

            if log_name not in excluded_logs:

                log_path = self.internal_log_dir / log_name

                consolidated_content += log_path.read_text(
                    encoding="utf-8"
                )

        self.runner_log_file.write_text(
            consolidated_content,
            encoding="utf-8"
        )


    def run_cleanup(self, internal_log_dir=None):
        """Execute the isolated Bash cleanup function."""

        if internal_log_dir is None:

            internal_log_dir = self.internal_log_dir

        return subprocess.run(
            [
                "bash",
                "-c",
                """
source "$1"

WORKSPACE_DIR="$2"

WORKSPACE_LOG_DIR="$3"

RUNNER_LOG_FILE="$4"

cleanup_internal_verification_logs
""",
                "bash",
                str(self.runner_path),
                str(self.workspace_dir),
                str(internal_log_dir),
                str(self.runner_log_file),
            ],
            capture_output=True,
            text=True
        )


    def remaining_internal_logs(self):
        """Return the existing expected internal diagnostic files."""

        return {
            log_name
            for log_name in self.EXPECTED_LOGS
            if (self.internal_log_dir / log_name).is_file()
        }


    def test_successful_cleanup(self):
        """
        Verify removal of redundant logs while preserving
        the consolidated log and unrelated files.
        """

        original_content = self.runner_log_file.read_bytes()

        unrelated_file = self.internal_log_dir / "unrelated.txt"

        unrelated_file.write_text(
            "Do not remove this file",
            encoding="utf-8"
        )

        result = self.run_cleanup()

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            self.remaining_internal_logs(),
            set()
        )

        self.assertEqual(
            self.runner_log_file.read_bytes(),
            original_content
        )

        self.assertTrue(unrelated_file.is_file())

        self.assertIn(
            "Removed internal logs: 10",
            result.stdout
        )


    def test_incomplete_consolidated_log(self):
        """
        Verify that incomplete consolidation prevents
        deletion of every internal diagnostic log.
        """

        self.create_consolidated_log(
            excluded_logs=("equivalence.log",)
        )

        result = self.run_cleanup()

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Internal log is not fully preserved: equivalence.log",
            result.stderr
        )

        self.assertEqual(
            self.remaining_internal_logs(),
            set(self.EXPECTED_LOGS)
        )


    def test_missing_internal_log(self):
        """Verify detection of a missing internal diagnostic log."""

        missing_log = "equivalence.log"

        (self.internal_log_dir / missing_log).unlink()

        result = self.run_cleanup()

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Required internal log not found",
            result.stderr
        )

        self.assertEqual(
            self.remaining_internal_logs(),
            set(self.EXPECTED_LOGS) - {missing_log}
        )


    def test_empty_internal_log(self):
        """Verify rejection of an empty internal diagnostic log."""

        empty_log = self.internal_log_dir / "equivalence.log"

        empty_log.write_text(
            "",
            encoding="utf-8"
        )

        result = self.run_cleanup()

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Internal log is empty: equivalence.log",
            result.stderr
        )

        self.assertEqual(
            self.remaining_internal_logs(),
            set(self.EXPECTED_LOGS)
        )


    def test_missing_consolidated_log(self):
        """
        Verify that missing consolidated diagnostics prevent
        removal of original internal logs.
        """

        self.runner_log_file.unlink()

        result = self.run_cleanup()

        self.assertEqual(result.returncode, 2)

        self.assertEqual(
            self.remaining_internal_logs(),
            set(self.EXPECTED_LOGS)
        )


    def test_symbolic_link_rejection(self):
        """Verify that unexpected symbolic links prevent cleanup."""

        external_file = self.test_root / "external.log"

        external_content = "External diagnostic file\n"

        external_file.write_text(
            external_content,
            encoding="utf-8"
        )

        linked_log = self.internal_log_dir / "equivalence.log"

        linked_log.unlink()

        linked_log.symlink_to(external_file)

        self.create_consolidated_log()

        result = self.run_cleanup()

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Unexpected symbolic link",
            result.stderr
        )

        self.assertTrue(linked_log.is_symlink())

        self.assertEqual(
            external_file.read_text(encoding="utf-8"),
            external_content
        )

        self.assertEqual(
            self.remaining_internal_logs(),
            set(self.EXPECTED_LOGS)
        )


    def test_incorrect_internal_log_directory(self):
        """
        Verify rejection of a log directory outside
        the expected simulation workspace location.
        """

        incorrect_directory = self.test_root / "incorrect_logs"

        incorrect_directory.mkdir()

        result = self.run_cleanup(
            internal_log_dir=incorrect_directory
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Internal log directory is outside the expected location",
            result.stderr
        )

        self.assertEqual(
            self.remaining_internal_logs(),
            set(self.EXPECTED_LOGS)
        )


    def test_windows_line_endings(self):
        """
        Verify preservation of Windows CRLF diagnostic logs
        inside a consolidated log using Linux LF endings.
        """

        windows_log = self.internal_log_dir / "xvhdl.log"

        windows_log.write_bytes(
            b"VHDL compilation started\r\n"
            b"VHDL compilation completed\r\n"
        )

        self.create_consolidated_log()

        result = self.run_cleanup()

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            self.remaining_internal_logs(),
            set()
        )

        self.assertIn(
            "VHDL compilation started\n"
            "VHDL compilation completed\n",
            self.runner_log_file.read_text(encoding="utf-8")
        )


# ======================================================================
# Sequential experiment export integration tests
# ======================================================================

class TestExperimentExportIntegration(unittest.TestCase):
    """Validate experiment allocation and log relocation integration."""


    def setUp(self):
        """Create an isolated verification export environment."""

        self.temp_directory = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp_directory.cleanup)

        self.test_root = Path(self.temp_directory.name)

        self.build_directory = self.test_root / "build"

        self.workspace_directory = self.test_root / "run_TEST0001"

        self.original_log = self.test_root / "temporary_runner.log"

        self.runner_path = (
            Path(__file__).resolve().parents[1] / "run_xsim.sh"
        )

        self.build_directory.mkdir()

        self.workspace_directory.mkdir()

        self.original_content = "Original diagnostic content\n"

        self.original_log.write_text(
            self.original_content,
            encoding="utf-8"
        )


    def run_runner(self, commands):
        """Execute isolated verification runner functions."""

        bash_commands = """
source "$1"

BUILD_DIR="$2"

WORKSPACE_DIR="$3"

RUNNER_LOG_FILE="$4"

EXPORTED_DATASET_COUNT=3

""" + commands

        return subprocess.run(
            [
                "bash",
                "-c",
                bash_commands,
                "bash",
                str(self.runner_path),
                str(self.build_directory),
                str(self.workspace_directory),
                str(self.original_log),
            ],
            capture_output=True,
            text=True,
            timeout=30
        )


    # ------------------------------------------------------------------
    # Test 1: Sequential experiment export directories
    # ------------------------------------------------------------------

    def test_sequential_export_directories(self):
        """Verify sequential EXP experiment directory allocation."""

        result = self.run_runner(
            """
prepare_export_directory

echo "First experiment: $RUN_ID"

prepare_export_directory

echo "Second experiment: $RUN_ID"
"""
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=result.stderr
        )

        self.assertIn(
            "First experiment: exp_run_000001",
            result.stdout
        )

        self.assertIn(
            "Second experiment: exp_run_000002",
            result.stdout
        )

        self.assertTrue(
            (self.build_directory / "exp_run_000001").is_dir()
        )

        self.assertTrue(
            (self.build_directory / "exp_run_000002").is_dir()
        )


    # ------------------------------------------------------------------
    # Test 2: Independent simulation workspace identity
    # ------------------------------------------------------------------

    def test_invalid_workspace_identifier(self):
        """
        Verify that an invalid simulation workspace identifier
        is rejected before experiment allocation.
        """

        result = self.run_runner(
            """
WORKSPACE_DIR="$BUILD_DIR/invalid_workspace"

prepare_export_directory
"""
        )

        self.assertEqual(
            result.returncode,
            2
        )

        self.assertIn(
            "Invalid simulation workspace identifier",
            result.stderr
        )

        self.assertEqual(
            list(self.build_directory.iterdir()),
            []
        )


    # ------------------------------------------------------------------
    # Test 3: Unit-specific consolidated diagnostic log
    # ------------------------------------------------------------------

    def test_unit_specific_log_relocation(self):
        """
        Verify unit-specific diagnostic log naming,
        content preservation and artifact counters.
        """

        result = self.run_runner(
            """
prepare_export_directory

relocate_runner_log

echo "Experiment ID: $RUN_ID"

echo "Log filename: ${RUNNER_LOG_FILE##*/}"

echo "Exported logs: $EXPORTED_LOG_COUNT"

echo "Exported artifacts: $EXPORTED_ARTIFACT_COUNT"
"""
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=result.stderr
        )

        experiment_directory = (
            self.build_directory / "exp_run_000001"
        )

        relocated_log = (
            experiment_directory / "exp_run_000001.log"
        )

        self.assertTrue(
            relocated_log.is_file()
        )

        self.assertFalse(
            self.original_log.exists()
        )

        self.assertIn(
            self.original_content,
            relocated_log.read_text(encoding="utf-8")
        )

        self.assertIn(
            "Log filename: exp_run_000001.log",
            result.stdout
        )

        self.assertIn(
            "Exported logs: 1",
            result.stdout
        )

        self.assertIn(
            "Exported artifacts: 4",
            result.stdout
        )


    # ------------------------------------------------------------------
    # Test 4: Prevent existing diagnostic log replacement
    # ------------------------------------------------------------------

    def test_existing_diagnostic_log_protection(self):
        """Verify that an existing diagnostic log is not overwritten."""

        result = self.run_runner(
            """
prepare_export_directory

printf "Existing diagnostic log\\n" \
    > "$EXPORT_DIR/$RUN_ID.log"

relocate_runner_log
"""
        )

        self.assertEqual(
            result.returncode,
            2
        )

        self.assertIn(
            "Persistent runner log already exists",
            result.stderr
        )

        existing_log = (
            self.build_directory
            / "exp_run_000001"
            / "exp_run_000001.log"
        )

        self.assertEqual(
            existing_log.read_text(encoding="utf-8"),
            "Existing diagnostic log\n"
        )

        self.assertTrue(
            self.original_log.is_file()
        )

        self.assertEqual(
            self.original_log.read_text(encoding="utf-8"),
            self.original_content
        )


    # ------------------------------------------------------------------
    # Test 5: Reject missing original diagnostic logs
    # ------------------------------------------------------------------

    def test_missing_original_diagnostic_log(self):
        """Verify rejection of a missing original diagnostic log."""

        self.original_log.unlink()

        result = self.run_runner(
            """
prepare_export_directory

relocate_runner_log
"""
        )

        self.assertEqual(
            result.returncode,
            2
        )

        self.assertIn(
            "Consolidated runner log does not exist",
            result.stderr
        )

        expected_log = (
            self.build_directory
            / "exp_run_000001"
            / "exp_run_000001.log"
        )

        self.assertFalse(
            expected_log.exists()
        )


# ----------------------------------------------------------------------
# Python test execution entry point
# ----------------------------------------------------------------------

if __name__ == "__main__":
    unittest.main()