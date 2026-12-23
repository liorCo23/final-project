# Shared Arithmetic Verification Infrastructure

## Purpose

This directory contains reusable verification components shared across
the FP16 arithmetic library.

The objective is to reduce duplicated verification software and establish
a consistent methodology for EXP, LN, ADD, SUB, DIV and future nonlinear
operator implementations.

## Directory Structure

```text
common/
├── README.md
└── verify/
    ├── checks.sh
    ├── experiments.sh
    ├── logging.sh
    ├── present_failures.py
    └── tests/
        ├── test_experiments.py
        ├── test_logging.py
        └── test_present_failures.py
```

## Implemented Components

| Component | Responsibility |
|---|---|
| `checks.sh` | Shared command validation, file validation and infrastructure error handling |
| `logging.sh` | Consolidated diagnostic logging, terminal verbosity and verification stage reporting |
| `experiments.sh` | Sequential experiment allocation, persistent counters and concurrent allocation protection |
| `present_failures.py` | Grouped numerical failure presentation and configurable display limits |

## Consolidated Diagnostic Logging

The shared logging infrastructure supports three terminal verbosity levels:

- **Quiet:** Essential verification results and errors.
- **Normal:** Concise stage summaries and numerical verification results.
- **Verbose:** Complete diagnostic output.

Diagnostic information is preserved independently of terminal verbosity.

Completed verification experiments export a single consolidated diagnostic
log containing the simulation, numerical analysis and verification
diagnostics.

## Sequential Experiment Management

Experiment identifiers follow the convention:

```text
<unit>_run_<six-digit-sequence>
```

Examples:

```text
exp_run_000001
exp_run_000002
ln_run_000001
add_run_000001
```

Each arithmetic unit maintains an independent sequence.

The allocation mechanism uses persistent sequence metadata, existing
experiment identifiers and exclusive filesystem locking to prevent
duplicate allocation during concurrent executions.

Deleted experiment identifiers are not reused while the corresponding
persistent sequence metadata is retained.

Temporary simulation workspace identifiers remain independent of the
persistent experiment identifiers.

## Numerical Failure Presentation

Numerical mismatches are grouped by vector and hardware lane.

The failure presentation utility supports configurable display limits,
including complete failure presentation and summary-only presentation.

Terminal display limits do not alter numerical datasets or remove
failure records from persistent diagnostic logs.

## Automated Tests

Execute the shared verification tests from the repository root:

```bash
python3 -m unittest discover \
    -s arithmetic/common/verify/tests \
    -v
```

| Test Suite | Passing Tests |
|---|---:|
| Shared logging | 15 |
| Numerical failure presentation | 12 |
| Experiment allocation | 10 |
| Total | 37 |

These tests execute using isolated temporary directories and do not
require the Vivado simulator.

## Current Integration Status

EXP is the first arithmetic unit integrated with the shared verification
infrastructure.

The shared components have been validated through automated software
testing and complete XSim verification experiments.

Future arithmetic units can reuse these components while implementing
their own operator-specific stimuli, numerical reference models,
testbenches and verification policies.

## Future Development

- Shared FP16 encoding and decoding utilities.
- Reusable numerical comparison and analysis infrastructure.
- Generalized test vector handling.
- Shared simulator execution utilities.
- Reusable experiment reporting and fingerprint management.
- Integration with additional arithmetic and nonlinear operators.

## Related Documentation

- [Arithmetic library overview](../README.md)
- [EXP verification infrastructure](../exp/verify/README.md)
- [Shared infrastructure diagrams](docs/diagrams/)