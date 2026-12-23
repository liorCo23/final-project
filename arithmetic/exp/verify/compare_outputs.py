# Standard command-line argument parsing.
import argparse

# Access standard error output and process exit codes.
import sys

# Platform-independent filesystem path handling.
from pathlib import Path


def positive_int(value):
    """
    Convert a command-line argument into a positive integer.

    This function ensures that verification configuration values,
    such as the number of lanes and expected vectors, are strictly
    greater than zero.

    Args:
        value (str): Raw argument received from the command line.

    Returns:
        int: Validated positive integer.

    Raises:
        argparse.ArgumentTypeError: If the supplied value is not
        an integer or is less than or equal to zero.
    """

    # Attempt to convert the command-line string into an integer.
    try:
        number = int(value)

    # Reject values that cannot be represented as integers.
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"'{value}' is not a valid integer."
        )

    # Reject zero and negative values because a verification run
    # must contain at least one lane and one test vector.
    if number <= 0:
        raise argparse.ArgumentTypeError(
            f"'{value}' must be a positive integer."
        )

    # Return the validated integer to argparse.
    return number

def parse_args():
    """
    Define and parse the command-line arguments required for
    bit-exact hardware output equivalence checking.

    Returns:
        argparse.Namespace: An object containing the parsed arguments.
    """

    # Create the argument parser and provide a description of the script.
    # This description is displayed when the user specifies --help.
    parser = argparse.ArgumentParser(
        description="Compare hardware output files for bit-exact equivalence."
    )

    # ------------------------------------------------------------------
    # Positional arguments
    # ------------------------------------------------------------------
    # Positional arguments are mandatory and are identified by their
    # order in the command line rather than by an option name.

    # Path to the original, trusted hardware output file.
    # This file serves as the reference for equivalence checking.
    # type=Path converts the supplied string into a Path object.
    parser.add_argument(
        "baseline",
        type=Path,
        help="Path to the baseline output file."
    )

    # Path to the candidate hardware output file being evaluated.
    # Each output encoding in this file will eventually be compared
    # against its corresponding encoding in the baseline file.
    parser.add_argument(
        "candidate",
        type=Path,
        help="Path to the candidate output file."
    )

    # ------------------------------------------------------------------
    # Named command-line options
    # ------------------------------------------------------------------
    # Named options allow the verification configuration to be changed
    # without modifying the Python source code.

    # Number of parallel hardware lanes represented by each output row.
    # The default value is 8, corresponding to our EXPx8 wrapper.
    # type=int converts the supplied argument into an integer.
    parser.add_argument(
        "--lanes",
        type=positive_int,
        default=8,
        help="Number of lanes per vector (default: 8)."
    )

    # Expected number of vectors in each output file.
    # This value will be used to detect incomplete simulations,
    # missing output rows, or unexpected additional vectors.
    #
    # required=True forces the user to explicitly provide this option,
    # preventing incomplete output files from accidentally passing
    # equivalence verification.
    parser.add_argument(
        "--expected-vectors",
        type=positive_int,
        required=True,
        help="Expected number of vectors in each output file."
    )

    # Parse the arguments supplied through the command line.
    # argparse automatically handles missing required arguments,
    # invalid argument types, unrecognized options, and --help.
    #
    # The returned Namespace provides access to the parsed values:
    # args.baseline
    # args.candidate
    # args.lanes
    # args.expected_vectors
    return parser.parse_args()


def read_output_file(file_path):
    """
    Read and normalize a hardware simulation output file.

    Each line represents a single output vector, containing
    whitespace-separated hexadecimal output encodings.

    Args:
        file_path (Path): Path to the hardware output file.

    Returns:
        list[list[str]]: A two-dimensional list containing
        normalized hexadecimal output encodings.

        The first index represents the vector index.
        The second index represents the lane index.

    Raises:
        OSError: If the file cannot be opened or read.
        UnicodeError: If the file cannot be decoded as ASCII.
    """

    # Store all output vectors read from the file.
    vectors = []

    # Open the file in read-only text mode.
    # The context manager automatically closes the file
    # when the reading operation is complete.
    #
    # ASCII is sufficient because hardware output files
    # contain hexadecimal characters and whitespace.
    #
    # newline=None enables universal newline handling,
    # supporting both Linux LF and Windows CRLF endings.
    with file_path.open(
        mode="r",
        encoding="ascii",
        newline=None
    ) as file:

        # Process the output file one line at a time.
        for line in file:

            # Split the line into individual lane encodings.
            # split() automatically handles leading, trailing,
            # and repeated whitespace.
            tokens = line.split()

            # Normalize hexadecimal capitalization so that
            # uppercase and lowercase encodings compare equally.
            normalized_tokens = []

            for token in tokens:
                normalized_tokens.append(token.upper())

            # Store the normalized output vector.
            # Preserve the original vector and lane ordering.
            vectors.append(normalized_tokens)

    # Return all normalized output vectors.
    return vectors


def validate_output_file(file_path, vectors, lanes, expected_vectors):
    """
    Validate the structure and hexadecimal encodings of a
    hardware simulation output file.

    Args:
        file_path (Path):
            Path to the output file, used in diagnostic messages.

        vectors (list[list[str]]):
            Normalized output vectors returned by read_output_file().

        lanes (int):
            Expected number of hardware lanes per vector.

        expected_vectors (int):
            Expected total number of output vectors.

    Raises:
        ValueError:
            If the vector count, lane count, or hexadecimal
            encoding format is invalid.
    """

    # Define the characters permitted in a hexadecimal encoding.
    # All tokens have already been converted to uppercase
    # by read_output_file().
    valid_hex_chars = "0123456789ABCDEF"

    # ------------------------------------------------------------------
    # Validate the total number of vectors
    # ------------------------------------------------------------------

    actual_vectors = len(vectors)

    # Reject incomplete simulations and unexpected additional vectors.
    if actual_vectors != expected_vectors:
        raise ValueError(
            f"{file_path}: Expected {expected_vectors} vectors, "
            f"but found {actual_vectors}."
        )

    # ------------------------------------------------------------------
    # Validate each individual vector
    # ------------------------------------------------------------------

    # Start vector numbering at 1 to match the testbench reports
    # and the corresponding line numbers in the output file.
    for vector_index, vector in enumerate(vectors, start=1):

        # Each vector must contain exactly one output per hardware lane.
        actual_lanes = len(vector)

        if actual_lanes != lanes:
            raise ValueError(
                f"{file_path}: Vector {vector_index}: "
                f"Expected {lanes} lanes, but found {actual_lanes}."
            )

        # --------------------------------------------------------------
        # Validate each individual lane encoding
        # --------------------------------------------------------------

        # Lane numbering starts at 0 to match the SystemVerilog
        # packed-array indices.
        for lane_index, token in enumerate(vector):

            # A 16-bit hardware output must contain exactly
            # four hexadecimal characters.
            if len(token) != 4:
                raise ValueError(
                    f"{file_path}: Vector {vector_index}, "
                    f"Lane {lane_index}: Invalid encoding '{token}'. "
                    f"Expected exactly 4 hexadecimal characters."
                )

            # Examine every character in the output encoding.
            for char in token:

                # Reject characters that do not belong to the
                # hexadecimal character set.
                if char not in valid_hex_chars:
                    raise ValueError(
                        f"{file_path}: Vector {vector_index}, "
                        f"Lane {lane_index}: Invalid encoding '{token}'. "
                        f"Character '{char}' is not hexadecimal."
                    )


def compare_outputs(baseline_vectors, candidate_vectors):
    """
    Perform bit-exact comparison between two validated
    hardware output datasets.

    Both datasets must have already passed structural validation,
    ensuring identical vector counts and lane counts.

    Args:
        baseline_vectors (list[list[str]]):
            Normalized and validated baseline output vectors.

        candidate_vectors (list[list[str]]):
            Normalized and validated candidate output vectors.

    Returns:
        list[dict]:
            A list containing information about every mismatching
            hardware output. An empty list indicates equivalence.
    """

    # Store information about every detected output mismatch.
    mismatches = []

    # Determine the total number of vectors.
    num_vectors = len(baseline_vectors)

    # Iterate over every output vector.
    for vector_index in range(num_vectors):

        # Retrieve the corresponding baseline and candidate vectors.
        baseline_vector = baseline_vectors[vector_index]
        candidate_vector = candidate_vectors[vector_index]

        # Determine the number of lanes in the current vector.
        num_lanes = len(baseline_vector)

        # Compare corresponding outputs in every hardware lane.
        for lane_index in range(num_lanes):

            # Retrieve the normalized hexadecimal output encodings.
            baseline_value = baseline_vector[lane_index]
            candidate_value = candidate_vector[lane_index]

            # Perform exact hexadecimal string comparison.
            # Any difference represents a different 16-bit encoding.
            if baseline_value != candidate_value:

                # Record the location and values of the mismatch.
                mismatch = {
                    "vector": vector_index + 1,
                    "lane": lane_index,
                    "baseline": baseline_value,
                    "candidate": candidate_value
                }

                # Preserve the mismatch for later reporting.
                mismatches.append(mismatch)

    # Return all detected mismatches.
    # An empty list means all output encodings are identical.
    return mismatches


def report_results(num_vectors, num_lanes, mismatches):
    """
    Calculate and display the hardware output equivalence report.

    Args:
        num_vectors (int):
            Total number of validated output vectors.

        num_lanes (int):
            Number of hardware lanes per vector.

        mismatches (list[dict]):
            List of mismatches detected by compare_outputs().

    Returns:
        None
    """

    # ------------------------------------------------------------------
    # Calculate equivalence statistics
    # ------------------------------------------------------------------

    # Each vector contains one output from every hardware lane.
    total_comparisons = num_vectors * num_lanes

    # Each entry in the mismatch list represents one different
    # hardware output encoding.
    num_mismatches = len(mismatches)

    # Determine how many output encodings matched exactly.
    num_matches = total_comparisons - num_mismatches

    # Calculate the percentage of identical output encodings.
    # Division by zero is prevented by our positive_int validation.
    equivalence_rate = (num_matches / total_comparisons) * 100

    # ------------------------------------------------------------------
    # Display the verification summary
    # ------------------------------------------------------------------

    print("\n" + "=" * 48)
    print("Hardware Output Equivalence Report")
    print("=" * 48)

    print(f"Baseline vectors:    {num_vectors}")
    print(f"Candidate vectors:   {num_vectors}")
    print(f"Lanes per vector:    {num_lanes}")
    print(f"Total comparisons:   {total_comparisons}")
    print(f"Matching outputs:    {num_matches}")
    print(f"Mismatching outputs: {num_mismatches}")

    # Display the equivalence rate with six decimal places.
    print(f"Equivalence rate:    {equivalence_rate:.6f}%")

    print("=" * 48)

    # ------------------------------------------------------------------
    # Display the final equivalence result
    # ------------------------------------------------------------------

    # Bit-exact equivalence requires zero mismatching outputs.
    if num_mismatches == 0:
        print("PASS: Bit-exact output equivalence")

    else:
        print("FAIL: Hardware output differences detected")

        # Limit the number of displayed mismatches to prevent
        # excessive terminal output for large verification workloads.
        max_displayed_mismatches = 10

        print("\nMismatch details:")

        # Display the vector index, lane index, and both encodings.
        for mismatch in mismatches[:max_displayed_mismatches]:

            print(
                f"Vector {mismatch['vector']} | "
                f"Lane {mismatch['lane']} | "
                f"Baseline={mismatch['baseline']} | "
                f"Candidate={mismatch['candidate']}"
            )

        # Inform the user if additional mismatches were not displayed.
        if num_mismatches > max_displayed_mismatches:

            remaining = num_mismatches - max_displayed_mismatches

            print(f"... {remaining} additional mismatches not displayed.")


def main():
    """
    Main entry point of the hardware output equivalence checker.

    Coordinates argument parsing, file reading, structural
    validation, and error reporting.

    Returns:
        int: Process exit code.
    """

    # Retrieve and validate the command-line configuration.
    args = parse_args()

    try:

        # Read and normalize both hardware output files.
        baseline_vectors = read_output_file(args.baseline)
        candidate_vectors = read_output_file(args.candidate)

        # Validate the baseline output file.
        validate_output_file(
            args.baseline,
            baseline_vectors,
            args.lanes,
            args.expected_vectors
        )

        print("PASS: Baseline output file validation")

        # Validate the candidate output file.
        validate_output_file(
            args.candidate,
            candidate_vectors,
            args.lanes,
            args.expected_vectors
        )

        print("PASS: Candidate output file validation")

    # Handle missing files, permission problems, and other
    # filesystem-related errors.
    except OSError as error:

        print(f"ERROR: {error}", file=sys.stderr)
        return 2

    # Handle malformed output files and invalid text encodings.
    # UnicodeError is a subclass of ValueError.
    except ValueError as error:

        print(f"ERROR: {error}", file=sys.stderr)
        return 2

        # Perform bit-exact comparison after successful file validation.
    mismatches = compare_outputs(
        baseline_vectors,
        candidate_vectors
    )

    # Calculate statistics and display the formatted
    # hardware output equivalence report.
    report_results(
        args.expected_vectors,
        args.lanes,
        mismatches
    )

    # Return success only when every output encoding matches.
    if len(mismatches) == 0:
        return 0

    # Valid files were compared, but output differences exist.
    return 1

# ----------------------------------------------------------------------
# Script entry point
# ----------------------------------------------------------------------
# Execute main() only when this file is run directly.
#
# If this file is imported by another Python module, main() will not
# execute automatically. This allows its functions to be reused by
# other arithmetic verification scripts in the future.
# Execute main() and communicate its return value
# to the operating system as the process exit code.
if __name__ == "__main__":
    sys.exit(main())