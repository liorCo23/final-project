# Shared Arithmetic Infrastructure

This directory is reserved for reusable components shared across
the FP16 arithmetic library.

## Purpose

The shared infrastructure is intended to reduce duplicated
implementation and verification software across EXP, LN, ADD,
SUB and DIV.

Potential reusable components include:

- FP16 encoding and decoding utilities.
- Numerical comparison policies.
- Test vector handling.
- Simulator execution and logging.
- Hardware output validation.
- Experiment metadata and fingerprints.
- Numerical accuracy reporting.
- Persistent artifact management.
- Automated verification software tests.

## Current Status

The directory structure has been established.

The EXP module currently contains the first completed implementation
of the automated arithmetic verification workflow.

Reusable components remain within the EXP verification directory
until their interfaces are defined and validated for migration.

Shared infrastructure implementation is planned; the presence of
this directory does not imply that all common modules already exist.

## Reference Implementation

See the [EXP verification infrastructure](../exp/verify/README.md).