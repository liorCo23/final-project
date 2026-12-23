#!/usr/bin/env bash

# ======================================================================
# Shared Arithmetic Verification - Infrastructure Checks
# ======================================================================
#
# Purpose:
#   Provide reusable infrastructure validation and error handling
#   functions for arithmetic verification runners.
#
# This file is intended to be sourced by a verification runner.
#
# ======================================================================


# ----------------------------------------------------------------------
# Infrastructure error handling
# ----------------------------------------------------------------------

# Display an infrastructure or configuration error and terminate
# the verification runner with exit code 2.

fail() {

    local message="$1"

    echo "ERROR: $message" >&2

    exit 2
}


# ----------------------------------------------------------------------
# Required command validation
# ----------------------------------------------------------------------

require_command() {

    local command_name="$1"

    # Search for the command in the current execution environment.
    # Suppress its output because only the exit status is required.

    if ! command -v "$command_name" >/dev/null 2>&1; then

        fail "Required command not found: $command_name"

    fi

    echo "PASS: Required command found: $command_name"
}


# ----------------------------------------------------------------------
# Required file validation
# ----------------------------------------------------------------------

require_file() {

    local file_path="$1"

    # Verify that the path refers to an existing regular file.

    if [[ ! -f "$file_path" ]]; then

        fail "Required file not found: $file_path"

    fi

    # Verify that the file is readable.

    if [[ ! -r "$file_path" ]]; then

        fail "Required file is not readable: $file_path"

    fi

    echo "PASS: Required file found: $file_path"
}