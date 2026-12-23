"""
Shared arithmetic verification failure presentation.

Read a numerical failure report and present failing vectors,
individual lane mismatches and aggregate failure statistics.

This module does not perform hardware simulation or modify
the original verification datasets.
"""

import argparse
import csv
import re

from collections import Counter, defaultdict
from pathlib import Path


# ----------------------------------------------------------------------
# Expected numerical failure report structure
# ----------------------------------------------------------------------

EXPECTED_HEADER = [
    "vector",
    "lane",
    "input",
    "expected",
    "actual",
    "reason",
]


# ----------------------------------------------------------------------
# Failure display limit validation
# ----------------------------------------------------------------------

def parse_failure_limit(value):
    """
    Accept a nonnegative integer or the special value 'all'.

    Return None when every failing vector should be displayed.
    """

    if value == "all":

        return None

    if re.fullmatch(r"[0-9]{1,9}", value) is None:

        raise argparse.ArgumentTypeError(
            "Failure limit must be a nonnegative integer or 'all'"
        )

    return int(value)


# ----------------------------------------------------------------------
# Read and group numerical failure records
# ----------------------------------------------------------------------

def read_failure_records(report_path, lanes):
    """
    Read numerical failure records from a TSV report.

    Group individual failing lane records by vector index.
    """

    grouped_failures = defaultdict(list)

    lane_counts = Counter()

    seen_positions = set()

    if lanes <= 0:

        raise ValueError("Lane count must be positive")

    with report_path.open(
        encoding="utf-8",
        newline=""
    ) as report_file:

        reader = csv.DictReader(
            report_file,
            delimiter="\t"
        )

        if reader.fieldnames != EXPECTED_HEADER:

            raise ValueError(
                "Unexpected failure report header"
            )

        for row in reader:

            if None in row or any(
                not row.get(field)
                for field in EXPECTED_HEADER
            ):

                raise ValueError(
                    f"Malformed failure record at line "
                    f"{reader.line_num}"
                )

            vector = int(row["vector"])

            lane = int(row["lane"])

            if vector < 1:

                raise ValueError(
                    f"Invalid vector index: {vector}"
                )

            if not 0 <= lane < lanes:

                raise ValueError(
                    f"Invalid lane index: {lane}"
                )

            position = (vector, lane)

            if position in seen_positions:

                raise ValueError(
                    f"Duplicate failure record: "
                    f"vector {vector}, lane {lane}"
                )

            seen_positions.add(position)

            grouped_failures[vector].append(row)

            lane_counts[lane] += 1

    return grouped_failures, lane_counts


# ----------------------------------------------------------------------
# Display grouped numerical failures
# ----------------------------------------------------------------------

def display_failures(
    grouped_failures,
    lane_counts,
    lanes,
    limit
):
    """
    Display aggregate statistics and a configurable number
    of failing vectors.
    """

    vector_indices = sorted(grouped_failures)

    total_vectors = len(vector_indices)

    total_failures = sum(lane_counts.values())

    if limit is None:

        displayed_vectors = total_vectors

    else:

        displayed_vectors = min(
            limit,
            total_vectors
        )

    omitted_vectors = (
        total_vectors - displayed_vectors
    )

    print()
    print("=" * 60)
    print("Exhaustive Numerical Failure Summary")
    print("=" * 60)

    print(f"Failing vectors:      {total_vectors}")
    print(f"Mismatching outputs:  {total_failures}")
    print(f"Displayed vectors:    {displayed_vectors}")
    print(f"Omitted vectors:      {omitted_vectors}")

    print()
    print("Failures per lane:")

    for lane in range(lanes):

        print(
            f"    Lane {lane}: {lane_counts[lane]}"
        )

    if total_failures == 0:

        print()
        print("PASS: No numerical failures detected")

        return

    if displayed_vectors == 0:

        return

    print()
    print("Detailed failing vectors:")
    print("-" * 60)

    for vector in vector_indices[:displayed_vectors]:

        print()
        print(f"Vector {vector}")

        records = sorted(
            grouped_failures[vector],
            key=lambda row: int(row["lane"])
        )

        for row in records:

            print(
                f"    Lane {row['lane']} | "
                f"Input={row['input'].upper()} | "
                f"Expected={row['expected'].upper()} | "
                f"Actual={row['actual'].upper()} | "
                f"Reason={row['reason']}"
            )

    if omitted_vectors:

        print()
        print(
            f"{omitted_vectors} additional failing "
            "vectors are available in the complete "
            "failure report."
        )

# ----------------------------------------------------------------------
# Command-line execution
# ----------------------------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Present grouped arithmetic "
            "verification failures."
        )
    )

    parser.add_argument(
        "report",
        type=Path,
        help="Path to the numerical failures.tsv file"
    )

    parser.add_argument(
        "--lanes",
        type=int,
        required=True,
        help="Number of hardware lanes per vector"
    )

    parser.add_argument(
        "--limit",
        type=parse_failure_limit,
        default=20,
        help=(
            "Maximum number of failing vectors "
            "to display, or 'all' (default: 20)"
        )
    )

    args = parser.parse_args()

    try:

        grouped_failures, lane_counts = (
            read_failure_records(
                args.report,
                args.lanes
            )
        )

        display_failures(
            grouped_failures,
            lane_counts,
            args.lanes,
            args.limit
        )

    except (OSError, ValueError) as error:

        parser.exit(
            2,
            f"ERROR: {error}\n"
        )

    return 0


if __name__ == "__main__":

    raise SystemExit(main())