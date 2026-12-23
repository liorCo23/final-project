#!/usr/bin/env bash

# ======================================================================
# Shared Arithmetic Verification Experiment Management
# ======================================================================
#
# Responsibilities:
#
#   - Allocate sequential experiment identifiers.
#   - Maintain independent numbering for each hardware unit.
#   - Preserve experiment numbering between executions.
#   - Prevent overwriting existing experiments.
#   - Prevent duplicate allocations during concurrent executions.
#
# ======================================================================


# ----------------------------------------------------------------------
# Allocate a sequential verification experiment directory
#
# Arguments:
#   $1 - Build directory
#   $2 - Arithmetic unit identifier
#
# Standard output:
#   Absolute path of the newly allocated experiment directory
#
# Exit codes:
#   0 - Successful allocation
#   2 - Infrastructure or configuration failure
# ----------------------------------------------------------------------

allocate_experiment_directory() {

    # Validate the number of supplied arguments.
    if (( $# != 2 )); then

        echo "ERROR: Expected build directory and unit identifier" >&2

        return 2

    fi


    local build_directory="$1"

    local unit_identifier="$2"


    # ------------------------------------------------------------------
    # Allocate the experiment using persistent sequence metadata
    # and an exclusive filesystem lock.
    # ------------------------------------------------------------------

    python3 - "$build_directory" "$unit_identifier" <<'PYTHON'

import sys
import os
import re
import fcntl
import tempfile

from pathlib import Path


# ----------------------------------------------------------------------
# Read allocation arguments
# ----------------------------------------------------------------------

build_directory = Path(sys.argv[1])

unit_identifier = sys.argv[2]


try:

    # ------------------------------------------------------------------
    # Validate the arithmetic unit identifier
    # ------------------------------------------------------------------

    if not re.fullmatch(
        r"[a-z][a-z0-9_]*",
        unit_identifier
    ):

        raise ValueError(
            f"Invalid arithmetic unit identifier: {unit_identifier}"
        )


    # ------------------------------------------------------------------
    # Validate the experiment build directory
    # ------------------------------------------------------------------

    build_directory = build_directory.resolve(strict=True)

    if not build_directory.is_dir():

        raise ValueError(
            f"Invalid experiment build directory: {build_directory}"
        )


    # ------------------------------------------------------------------
    # Define persistent experiment allocation metadata
    # ------------------------------------------------------------------

    lock_path = (
        build_directory / f".{unit_identifier}_run.lock"
    )

    sequence_path = (
        build_directory / f".{unit_identifier}_run_sequence"
    )

    experiment_pattern = re.compile(
        rf"{re.escape(unit_identifier)}_run_([0-9]{{6}})"
    )


    # ------------------------------------------------------------------
    # Reject unexpected symbolic links in allocation metadata
    # ------------------------------------------------------------------

    if lock_path.is_symlink() or sequence_path.is_symlink():

        raise ValueError(
            "Experiment allocation metadata must not use symbolic links"
        )


    # ------------------------------------------------------------------
    # Acquire exclusive experiment allocation lock
    # ------------------------------------------------------------------

    with lock_path.open("a+b") as lock_file:

        fcntl.flock(
            lock_file.fileno(),
            fcntl.LOCK_EX
        )


        # --------------------------------------------------------------
        # Read the persistent experiment sequence
        # --------------------------------------------------------------

        last_sequence = 0

        if sequence_path.exists():

            sequence_content = sequence_path.read_text(
                encoding="ascii"
            ).strip()

            if not re.fullmatch(
                r"[0-9]{6}",
                sequence_content
            ):

                raise ValueError(
                    "Invalid persistent experiment sequence"
                )

            last_sequence = int(sequence_content)


        # --------------------------------------------------------------
        # Inspect existing experiment identifiers
        # --------------------------------------------------------------

        for entry in build_directory.iterdir():

            match = experiment_pattern.fullmatch(entry.name)

            if match is not None:

                existing_sequence = int(match.group(1))

                last_sequence = max(
                    last_sequence,
                    existing_sequence
                )


        # --------------------------------------------------------------
        # Calculate the next experiment sequence
        # --------------------------------------------------------------

        next_sequence = last_sequence + 1

        if next_sequence > 999999:

            raise ValueError(
                "Experiment sequence capacity exceeded"
            )

        sequence_token = f"{next_sequence:06d}"

        run_id = (
            f"{unit_identifier}_run_{sequence_token}"
        )

        experiment_directory = build_directory / run_id


        # --------------------------------------------------------------
        # Persist the sequence using atomic file replacement
        # --------------------------------------------------------------

        temporary_path = None

        try:

            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="ascii",
                dir=build_directory,
                prefix=f".{unit_identifier}_sequence_",
                delete=False
            ) as temporary_file:

                temporary_path = Path(temporary_file.name)

                temporary_file.write(
                    sequence_token + "\n"
                )

                temporary_file.flush()

                os.fsync(temporary_file.fileno())

            os.replace(
                temporary_path,
                sequence_path
            )

        finally:

            if temporary_path is not None:

                temporary_path.unlink(
                    missing_ok=True
                )


        # --------------------------------------------------------------
        # Create the experiment directory without overwriting
        # an existing experiment.
        # --------------------------------------------------------------

        experiment_directory.mkdir(
            exist_ok=False
        )


        # --------------------------------------------------------------
        # Return the newly allocated experiment directory
        # --------------------------------------------------------------

        print(experiment_directory)


except (OSError, ValueError, RuntimeError) as error:

    print(
        f"ERROR: Experiment allocation failed: {error}",
        file=sys.stderr
    )

    sys.exit(2)

PYTHON
}