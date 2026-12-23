#!/usr/bin/env bash

# ======================================================================
# Shared Arithmetic Verification - Logging Infrastructure
# ======================================================================
#
# Purpose:
#   Provide reusable verification stage execution and diagnostic
#   output management.
#
# Design requirements:
#   - Preserve complete verification diagnostics.
#   - Reduce unnecessary terminal output.
#   - Preserve function variable assignments.
#   - Preserve verification failure behavior.
#   - Remain independent of arithmetic operator implementation.
#
# ======================================================================


# ----------------------------------------------------------------------
# Execute a verification stage with redirected diagnostic output
# ----------------------------------------------------------------------

# ----------------------------------------------------------------------
# Execute a verification stage with consolidated diagnostic logging
# ----------------------------------------------------------------------

run_logged_stage() {

    # ------------------------------------------------------------------
    # Extract stage configuration
    # ------------------------------------------------------------------

    local stage_name="$1"

    local log_path="$2"

    shift 2


    # ------------------------------------------------------------------
    # Resolve and validate terminal verbosity
    # ------------------------------------------------------------------

    local verbosity="${VERBOSITY:-normal}"

    case "$verbosity" in

        quiet|normal|verbose)
            ;;

        *)

            printf 'ERROR: Unsupported logging verbosity: %s\n' \
                "$verbosity" >&2

            return 2

            ;;

    esac


    # ------------------------------------------------------------------
    # Record the currently executing verification stage
    # ------------------------------------------------------------------

    ACTIVE_STAGE="$stage_name"

    ACTIVE_STAGE_LOG="$log_path"


    # ------------------------------------------------------------------
    # Preserve the original standard error destination
    # ------------------------------------------------------------------

    exec {ACTIVE_STAGE_ERROR_FD}>&2


    # ------------------------------------------------------------------
    # Record the current consolidated log size
    # ------------------------------------------------------------------

    local previous_log_size=0

    # Determine how many bytes were written by previous
    # verification stages.

    if [[ -f "$log_path" ]]; then

        previous_log_size="$(

            wc -c < "$log_path"

        )" || return 2

    fi


    # ------------------------------------------------------------------
    # Execute the requested verification stage
    # ------------------------------------------------------------------

    # Execute directly in the current Bash environment to
    # preserve global variable assignments.
    #
    # Append both standard output and standard error to the
    # consolidated diagnostic log.

    "$@" >> "$log_path" 2>&1

    local stage_status=$?


    # ------------------------------------------------------------------
    # Preserve unsuccessful command status
    # ------------------------------------------------------------------

    if (( stage_status != 0 )); then

        return "$stage_status"

    fi


    # ------------------------------------------------------------------
    # Display stage information according to terminal verbosity
    # ------------------------------------------------------------------

    case "$verbosity" in

        quiet)

            # Preserve diagnostics without displaying ordinary
            # stage completion messages.

            ;;


        normal)

            # Display a concise stage completion message.

            printf '[PASS] %s\n' "$stage_name"

            ;;


        verbose)

            # Display only the diagnostic information appended
            # during the current stage.
            #
            # Byte positions used by tail are one-based.

            tail -c "+$((previous_log_size + 1))" \
                -- "$log_path"

            printf '[PASS] %s\n' "$stage_name"

            ;;

    esac


    # ------------------------------------------------------------------
    # Release the saved error output descriptor
    # ------------------------------------------------------------------

    exec {ACTIVE_STAGE_ERROR_FD}>&-


    # ------------------------------------------------------------------
    # Clear active stage information
    # ------------------------------------------------------------------

    ACTIVE_STAGE=""

    ACTIVE_STAGE_LOG=""
}


# ----------------------------------------------------------------------
# Report diagnostic information for an unsuccessful verification stage
# ----------------------------------------------------------------------

report_logged_stage_failure() {

    local exit_code="$1"


    # ------------------------------------------------------------------
    # Determine whether a verification stage failed
    # ------------------------------------------------------------------

    if (( exit_code == 0 )); then

        return 0

    fi

    if [[ -z "${ACTIVE_STAGE:-}" ]]; then

        return 0

    fi


    # ------------------------------------------------------------------
    # Resolve the original diagnostic output destination
    # ------------------------------------------------------------------

    local diagnostic_fd="${ACTIVE_STAGE_ERROR_FD:-2}"


    # ------------------------------------------------------------------
    # Display failed stage information
    # ------------------------------------------------------------------

    echo >&"$diagnostic_fd"

    printf '[FAIL] %s\n' \
        "$ACTIVE_STAGE" >&"$diagnostic_fd"

    printf 'Exit code: %s\n' \
        "$exit_code" >&"$diagnostic_fd"

    printf 'Diagnostic log: %s\n' \
        "$ACTIVE_STAGE_LOG" >&"$diagnostic_fd"


    # ------------------------------------------------------------------
    # Display recent diagnostic output
    # ------------------------------------------------------------------

    if [[ -r "$ACTIVE_STAGE_LOG" ]]; then

        echo >&"$diagnostic_fd"

        echo "Recent diagnostic output:" >&"$diagnostic_fd"

        echo "------------------------" >&"$diagnostic_fd"

        tail -n 30 -- \
            "$ACTIVE_STAGE_LOG" >&"$diagnostic_fd"

    fi
}