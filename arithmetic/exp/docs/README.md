# EXP Technical Documentation

This directory contains technical diagrams documenting the EXP
hardware implementation and its verification infrastructure.

## Diagram Organization

| Directory | Contents |
|---|---|
| [hardware](diagrams/hardware/) | Arithmetic architecture and internal datapaths |
| [testbenches](diagrams/testbenches/) | Scalar, parallel and exhaustive testbench architecture |
| [project](diagrams/project/) | Development milestones and project checkpoints |
| [concepts](diagrams/concepts/) | Educational programming and engineering concepts |
| [verification/architecture](diagrams/verification/architecture/) | Overall verification architecture and policies |
| [verification/setup](diagrams/verification/setup/) | Environment, workspace and stimulus preparation |
| [verification/simulation](diagrams/verification/simulation/) | Compilation, elaboration and simulation execution |
| [verification/numerical_analysis](diagrams/verification/numerical_analysis/) | Numerical accuracy and consistency validation |
| [verification/equivalence](diagrams/verification/equivalence/) | Hardware output and simulator equivalence |
| [verification/artifacts](diagrams/verification/artifacts/) | Experiment identity and artifact preservation |
| [verification/reporting](diagrams/verification/reporting/) | Logging and persistent report generation |
| [verification/unit_testing](diagrams/verification/unit_testing/) | Automated software testing architecture |

## Documentation Conventions

New diagrams should be saved directly into the most appropriate
category using descriptive filenames.

Architectural diagrams represent the hardware or software design
at the corresponding development stage. Historical diagrams may
not reflect subsequent implementation changes.

Operator-independent infrastructure diagrams are maintained in the
[shared arithmetic documentation](../../common/docs/diagrams/).

EXP-specific diagrams remain within this directory.

Historical diagrams are preserved as documentation of previous
implementation stages.

## Related Documentation

- [EXP module overview](../README.md)
- [Verification methodology and results](../verify/README.md)