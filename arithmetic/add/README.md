# FP16 Addition Arithmetic Unit

## Mathematical Operation

`R = A + B`

## Purpose

This module is intended to provide reusable FP16 arithmetic
functionality for nonlinear computational architectures.

## Numerical Considerations

Exponent alignment, cancellation, normalization and rounding.

The exact numerical behavior and supported special-value cases
will be defined during implementation.

## Planned Development

- Define the mathematical and numerical specification.
- Evaluate available arithmetic core implementations.
- Develop the scalar RTL interface.
- Develop parallel configurations where required.
- Implement an independent numerical reference model.
- Develop self-checking testbenches.
- Perform functional and numerical verification.
- Evaluate hardware implementation characteristics.

## Development Status

Planned. No completed implementation or verified numerical
results are claimed at this stage.

## Shared Verification Methodology

See the [arithmetic library overview](../README.md) and the
[EXP reference verification infrastructure](../exp/verify/README.md).
