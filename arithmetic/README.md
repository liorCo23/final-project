# FP16 Arithmetic Library

This directory contains reusable hardware arithmetic units developed
for the project's nonlinear computational architectures.

The arithmetic library supports the development of FP16 Softmax
and provides independently verifiable computational building blocks.

## Arithmetic Units

| Module | Operation | Development Status |
|---|---|---|
| [EXP](exp/) | Exponential, e^x | Implemented and functionally verified; strict numerical mismatches remain |
| [LN](ln/) | Natural logarithm, ln(x) | Planned |
| [ADD](add/) | Addition, a + b | Planned |
| [SUB](sub/) | Subtraction, a - b | Planned |
| [DIV](div/) | Division, a / b | Planned |

## Arithmetic Architecture

The arithmetic units target IEEE 754 binary16 numerical
representations.

FloPoCo-generated VHDL arithmetic cores are retained where
appropriate and integrated using Verilog or SystemVerilog wrappers.

Both scalar and parallel arithmetic configurations may be developed
according to computational throughput and resource requirements.

## Verification Methodology

Each arithmetic unit will follow a consistent development process:

1. Mathematical and numerical specification.
2. Arithmetic core generation or implementation.
3. RTL wrapper development.
4. Independent software reference model.
5. Directed and exhaustive or randomized test generation.
6. Self-checking RTL testbenches.
7. Functional and numerical verification.
8. Numerical accuracy characterization.
9. Hardware synthesis and implementation evaluation.

Unary FP16 operations can be exhaustively tested across all 65,536
binary16 input encodings.

Binary operators require a different verification strategy because
their complete input space contains 2^32 input combinations.

## Shared Verification Infrastructure

The [common](common/) directory contains reusable verification
components shared across arithmetic units.

The initial shared infrastructure includes:

| Component | Responsibility |
|---|---|
| `checks.sh` | Command and file validation |
| `logging.sh` | Consolidated logging and terminal verbosity |
| `experiments.sh` | Sequential experiment allocation and persistent numbering |
| `present_failures.py` | Grouped numerical failure presentation |

The EXP module serves as the first implementation and validation
environment for this infrastructure.

Each arithmetic unit maintains independent experiment numbering
using the following convention:

- `exp_run_000001`
- `ln_run_000001`
- `add_run_000001`

The shared verification components have been validated through
automated software tests and complete EXP simulation experiments.

Operator-specific mathematical reference models, test stimuli
and testbenches remain within their corresponding arithmetic
module directories.

Further migration of reusable verification functionality into
the common infrastructure is planned.

See the [shared verification infrastructure documentation](common/README.md)
for additional implementation details.

## Current Verification Milestone

The initial EXP implementation has established:

- Exhaustive FP16 input encoding coverage.
- Mixed-language VHDL/SystemVerilog simulation.
- Independent numerical reference analysis.
- Bit-exact simulator equivalence.
- Automated experiment metadata and reporting.
- Verification software unit and integration testing.
- Consolidated diagnostic logging with three terminal verbosity levels.
- Configurable numerical failure presentation.
- Safe removal of redundant internal diagnostic logs.
- Sequential experiment numbering with independent operator identities.
- Concurrent experiment allocation protection.
- Byte-exact numerical dataset reproducibility.
- 167 passing automated verification software tests.

Detailed results are available in the
[EXP verification documentation](exp/verify/README.md).

## Module Organization

```text
operator/
├── rtl/       # Synthesizable hardware descriptions
├── tb/        # Functional verification testbenches
├── sim/       # Simulator configuration and waveform files
├── verify/    # Reference models and verification automation
├── docs/      # Technical documentation and diagrams
└── README.md
```

Generated simulation artifacts are maintained in ignored build
directories and are not committed as source files.