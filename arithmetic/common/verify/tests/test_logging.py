"""
Automated tests for the shared arithmetic verification
logging infrastructure.
"""

import subprocess
import tempfile
import unittest

from pathlib import Path


# ----------------------------------------------------------------------
# Resolve shared verification directory
# ----------------------------------------------------------------------

VERIFY_DIR = Path(__file__).resolve().parents[1]


# ----------------------------------------------------------------------
# Shared logging test class
# ----------------------------------------------------------------------

class TestLogging(unittest.TestCase):

    def setUp(self):
        """
        Create an isolated temporary directory for every test.
        """

        self.temp_directory = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp_directory.cleanup)

        self.log_path = (
            Path(self.temp_directory.name) / "stage.log"
        )


    def run_bash(self, commands):
        """
        Execute isolated Bash commands with the shared
        verification libraries loaded.
        """

        script = """
set -euo pipefail

source "$1/checks.sh"
source "$1/logging.sh"

TEST_LOG="$2"


VERBOSITY="normal"

""" + commands

        return subprocess.run(
            [
                "bash",
                "-c",
                script,
                "logging_test",
                str(VERIFY_DIR),
                str(self.log_path),
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )

    def test_shared_library_loading(self):
        """
        Verify that the logging functions become available
        when the shared library is sourced.
        """

        result = self.run_bash(
            """
declare -F run_logged_stage
declare -F report_logged_stage_failure
"""
        )

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "run_logged_stage",
            result.stdout
        )

        self.assertIn(
            "report_logged_stage_failure",
            result.stdout
        )

        self.assertEqual(result.stderr, "")

    def test_concise_success_output(self):
        """
        Verify that successful stage execution displays
        only a concise terminal completion message.
        """

        result = self.run_bash(
            """
example_stage() {

    echo "Checking dependency A"
    echo "Checking dependency B"
    echo "Checking dependency C"

}

run_logged_stage \
    "Dependency validation" \
    "$TEST_LOG" \
    example_stage
"""
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            result.stdout.strip(),
            "[PASS] Dependency validation"
        )

        self.assertNotIn(
            "Checking dependency",
            result.stdout
        )

        self.assertEqual(result.stderr, "")

    def test_diagnostic_output_preservation(self):
        """
        Verify that both standard output and standard error
        are preserved inside the diagnostic log.
        """

        result = self.run_bash(
            """
example_stage() {

    echo "Standard output message"

    echo "Standard error message" >&2

}

run_logged_stage \
    "Diagnostic preservation" \
    "$TEST_LOG" \
    example_stage
"""
        )

        self.assertEqual(result.returncode, 0)

        self.assertTrue(self.log_path.is_file())

        log_content = self.log_path.read_text(
            encoding="utf-8"
        )

        self.assertIn(
            "Standard output message",
            log_content
        )

        self.assertIn(
            "Standard error message",
            log_content
        )

        self.assertNotIn(
            "Standard output message",
            result.stdout
        )

        self.assertEqual(result.stderr, "")

    def test_global_variable_preservation(self):
        """
        Verify that a logged verification function executes
        in the current Bash environment.
        """

        result = self.run_bash(
            """
example_stage() {

    EXAMPLE_WORKSPACE="/example/workspace"

    EXAMPLE_VECTORS=8198

}

run_logged_stage \
    "Workspace initialization" \
    "$TEST_LOG" \
    example_stage

echo "Workspace: $EXAMPLE_WORKSPACE"

echo "Vectors: $EXAMPLE_VECTORS"
"""
        )

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "Workspace: /example/workspace",
            result.stdout
        )

        self.assertIn(
            "Vectors: 8198",
            result.stdout
        )

    def test_infrastructure_failure_diagnostics(self):
        """
        Verify that infrastructure failures are displayed
        in the original terminal despite log redirection.
        """

        result = self.run_bash(
            """
trap 'report_logged_stage_failure "$?"' EXIT

run_logged_stage \
    "File validation" \
    "$TEST_LOG" \
    require_file "/nonexistent/example_file.txt"

echo "Unexpected continuation"
"""
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "[FAIL] File validation",
            result.stderr
        )

        self.assertIn(
            "Required file not found",
            result.stderr
        )

        self.assertIn(
            "/nonexistent/example_file.txt",
            result.stderr
        )

        self.assertNotIn(
            "[PASS]",
            result.stdout
        )

        self.assertNotIn(
            "Unexpected continuation",
            result.stdout
        )

    def test_nonzero_exit_code_preservation(self):
        """
        Verify that logging does not replace an unsuccessful
        command's original exit code.
        """

        result = self.run_bash(
            """
trap 'report_logged_stage_failure "$?"' EXIT

example_stage() {

    echo "Example command failed" >&2

    return 7

}

run_logged_stage \
    "Command execution" \
    "$TEST_LOG" \
    example_stage
"""
        )

        self.assertEqual(result.returncode, 7)

        self.assertIn(
            "[FAIL] Command execution",
            result.stderr
        )

        self.assertIn(
            "Exit code: 7",
            result.stderr
        )

        self.assertIn(
            "Example command failed",
            result.stderr
        )

    def test_consecutive_stage_execution(self):
        """
        Verify successful execution of multiple consecutive
        logged verification stages.
        """

        result = self.run_bash(
            """
example_stage() {

    echo "Executing example stage"

}

for index in 1 2 3 4 5; do

    run_logged_stage \
        "Example stage $index" \
        "$TEST_LOG" \
        example_stage

done
"""
        )

        self.assertEqual(result.returncode, 0)

        for index in range(1, 6):

            self.assertIn(
                f"[PASS] Example stage {index}",
                result.stdout
            )

        self.assertEqual(
            result.stdout.count("[PASS]"),
            5
        )

        self.assertEqual(result.stderr, "")

    def test_active_stage_state_reset(self):
        """
        Verify that successful execution clears the active
        stage information used during failure reporting.
        """

        result = self.run_bash(
            """
example_stage() {

    echo "Successful execution"

}

run_logged_stage \
    "Example stage" \
    "$TEST_LOG" \
    example_stage

if [[ -n "$ACTIVE_STAGE" ||
      -n "$ACTIVE_STAGE_LOG" ]]; then

    exit 2

fi

echo "Active stage state cleared"
"""
        )

        self.assertEqual(result.returncode, 0)

        self.assertIn(
            "Active stage state cleared",
            result.stdout
        )

    def test_quiet_output(self):
        """
        Verify that quiet verbosity suppresses ordinary
        successful stage completion messages.
        """

        result = self.run_bash(
            """
VERBOSITY="quiet"

run_logged_stage \
    "Example stage" \
    "$TEST_LOG" \
    echo "Diagnostic information"
"""
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(result.stdout, "")

        self.assertEqual(result.stderr, "")

        self.assertEqual(
            self.log_path.read_text(encoding="utf-8"),
            "Diagnostic information\n"
        )

    def test_verbose_output(self):
        """
        Verify that verbose mode displays complete captured
        diagnostics together with the stage completion message.
        """

        result = self.run_bash(
            """
VERBOSITY="verbose"

example_stage() {

    echo "First diagnostic message"

    echo "Second diagnostic message" >&2

}

run_logged_stage \
    "Example stage" \
    "$TEST_LOG" \
    example_stage
"""
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            result.stdout.splitlines(),
            [
                "First diagnostic message",
                "Second diagnostic message",
                "[PASS] Example stage"
            ]
        )

        self.assertEqual(result.stderr, "")

        self.assertEqual(
            self.log_path.read_text(encoding="utf-8"),
            "First diagnostic message\n"
            "Second diagnostic message\n"
        )

    def test_log_equivalence_across_verbosity_levels(self):
        """
        Verify that the complete diagnostic log remains
        identical across all supported verbosity levels.
        """

        captured_logs = {}

        for verbosity in ("quiet", "normal", "verbose"):

            with self.subTest(verbosity=verbosity):

                # Reset the diagnostic log file before starting an
                # independent verbosity experiment.
                self.log_path.unlink(missing_ok=True)

                result = self.run_bash(
                    f"""
VERBOSITY="{verbosity}"

example_stage() {{

    echo "First diagnostic message"

    echo "Second diagnostic message" >&2

}}

run_logged_stage \
    "Example stage" \
    "$TEST_LOG" \
    example_stage
"""
                )

                self.assertEqual(result.returncode, 0)

                captured_logs[verbosity] = (
                    self.log_path.read_bytes()
                )

        self.assertEqual(
            captured_logs["quiet"],
            captured_logs["normal"]
        )

        self.assertEqual(
            captured_logs["normal"],
            captured_logs["verbose"]
        )

    def test_consolidated_log_preservation(self):
        """
        Verify that consecutive verification stages append
        their diagnostic output to a single log file.
        """

        result = self.run_bash(
            """
VERBOSITY="normal"

run_logged_stage \
    "Stage A" \
    "$TEST_LOG" \
    echo "Diagnostic A"

run_logged_stage \
    "Stage B" \
    "$TEST_LOG" \
    echo "Diagnostic B"

run_logged_stage \
    "Stage C" \
    "$TEST_LOG" \
    echo "Diagnostic C"
"""
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            self.log_path.read_text(encoding="utf-8"),
            "Diagnostic A\n"
            "Diagnostic B\n"
            "Diagnostic C\n"
        )

        self.assertEqual(
            result.stdout.splitlines(),
            [
                "[PASS] Stage A",
                "[PASS] Stage B",
                "[PASS] Stage C"
            ]
        )

        self.assertEqual(result.stderr, "")

    def test_verbose_output_without_duplication(self):
        """
        Verify that consecutive verbose stages display only
        their newly appended diagnostic information.
        """

        result = self.run_bash(
            """
VERBOSITY="verbose"

run_logged_stage \
    "Stage A" \
    "$TEST_LOG" \
    echo "Diagnostic A"

run_logged_stage \
    "Stage B" \
    "$TEST_LOG" \
    echo "Diagnostic B"
"""
        )

        self.assertEqual(result.returncode, 0)

        self.assertEqual(
            result.stdout.splitlines(),
            [
                "Diagnostic A",
                "[PASS] Stage A",
                "Diagnostic B",
                "[PASS] Stage B"
            ]
        )

        self.assertEqual(
            self.log_path.read_text(encoding="utf-8"),
            "Diagnostic A\n"
            "Diagnostic B\n"
        )

        self.assertEqual(result.stderr, "")

    def test_quiet_failure_diagnostics(self):
        """
        Verify that quiet verbosity never suppresses
        infrastructure failure diagnostics.
        """

        result = self.run_bash(
            """
VERBOSITY="quiet"

trap 'report_logged_stage_failure "$?"' EXIT

run_logged_stage \
    "File validation" \
    "$TEST_LOG" \
    require_file "/nonexistent/example_file.txt"
"""
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "[FAIL] File validation",
            result.stderr
        )

        self.assertIn(
            "Exit code: 2",
            result.stderr
        )

        self.assertIn(
            "Required file not found",
            result.stderr
        )

        self.assertIn(
            "/nonexistent/example_file.txt",
            result.stderr
        )

        self.assertEqual(result.stdout, "")

    def test_invalid_logging_verbosity(self):
        """
        Verify that the shared logging library independently
        rejects unsupported verbosity values.
        """

        result = self.run_bash(
            """
VERBOSITY="invalid"

run_logged_stage \
    "Example stage" \
    "$TEST_LOG" \
    echo "This command must not execute"
"""
        )

        self.assertEqual(result.returncode, 2)

        self.assertIn(
            "Unsupported logging verbosity",
            result.stderr
        )

        self.assertEqual(result.stdout, "")

        self.assertFalse(self.log_path.exists())



# ----------------------------------------------------------------------
# Direct execution entry point
# ----------------------------------------------------------------------

if __name__ == "__main__":
    unittest.main()