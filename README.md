# Mixed-Precision Transformer Hardware Accelerator

## Project Overview

B.Sc. Electrical Engineering Final Project | 2026–2027  
Bar-Ilan University | EnICS Laboratory

This project investigates the integration of FP16 nonlinear computational
units into an existing INT8-based Transformer hardware accelerator.

The primary research focuses on replacing the existing quantized Softmax
implementation with an FP16-based alternative and evaluating its numerical
accuracy, power, performance and area (PPA).

The project covers hardware architecture analysis, computer arithmetic,
RTL design, functional verification, hardware integration, synthesis,
FPGA implementation and comparative benchmarking.

## Reference Architecture

The existing EnICS TR-PTQ accelerator serves as the reference architecture
and comparison baseline.

Repository: https://github.com/enics-labs/TR-PTQ

The proposed architecture aims to preserve the existing:

- INT8-based linear computational architecture.
- Matrix multiplication and accumulation units.
- Memory organization.
- Computational dataflow and control architecture, wherever possible.

The primary architectural modifications include:

- FP16-based Softmax computation.
- FP16 arithmetic computational units.
- Bidirectional numerical conversion units.
- Required interface and control logic.
- Investigation of circuit-sharing opportunities within Softmax.

## Research Question

How does replacing the existing quantized Softmax implementation with an
FP16-based alternative affect numerical accuracy, power, performance and
area within an INT8-based Transformer accelerator, and what opportunities
exist for improving hardware efficiency through circuit sharing?

## Primary Project Objectives

- Analyze the existing TR-PTQ architecture.
- Develop a reusable FP16 arithmetic library.
- Develop and verify bidirectional numerical conversion units.
- Develop independent software reference models.
- Implement automated self-checking RTL testbenches.
- Investigate alternative Softmax mathematical formulations.
- Investigate dedicated, parallel and circuit-sharing architectures.
- Implement and integrate an FP16 Softmax architecture into TR-PTQ.
- Perform functional verification using GHDL and Cadence Xcelium.
- Perform FPGA synthesis, implementation and benchmarking.
- Compare the proposed architecture against the existing quantized baseline.

## FP16 Arithmetic Library

The project will develop a library of reusable and independently verified
FP16 arithmetic units.

| Unit | Mathematical Operation | Status |
|---|---|---|
| EXP | e^x | Core generated |
| LN | ln(x) | Planned |
| ADD | a + b | Planned |
| SUB | a - b | Planned |
| DIV | a / b | Planned |

Additional arithmetic units may be introduced according to the selected
computational architecture.

### Arithmetic Development Methodology

Each arithmetic unit will follow a consistent development process:

1. Mathematical and numerical specification.
2. Arithmetic core generation using FloPoCo, where supported.
3. RTL wrapper implementation.
4. Independent software reference model development.
5. Test vector generation.
6. Self-checking testbench implementation.
7. Functional verification.
8. Numerical accuracy characterization.
9. HDL integration or translation, where required.
10. Synthesis and hardware performance evaluation.

## Numerical Conversion Units

Dedicated numerical conversion units will enable communication between
the existing quantized datapath and the FP16 computational subsystem.

| Conversion | Status |
|---|---|
| INT8 to FP16 | Planned |
| FP16 to INT8 | Planned |

The conversion architectures will account for the actual numerical
representations and quantization parameters employed by TR-PTQ, including:

- Scaling.
- Rounding.
- Saturation.
- Zero-point correction, where applicable.
- Intermediate signal widths.
- Overflow and underflow behavior.

Each conversion unit will be independently verified.

The hardware and numerical overhead introduced by these conversions
will be included in the comparative evaluation.

## Proposed Softmax Architecture

The conceptual mixed-precision computational path is:

```text
Existing quantized datapath
             |
             v
Integer-to-FP16 conversion
             |
             v
       FP16 Softmax
             |
             v
FP16-to-integer conversion
             |
             v
Existing quantized datapath
```

The exact interfaces, intermediate widths and quantization parameters
will be determined through analysis of the existing TR-PTQ RTL.

### Mathematical Alternatives

The following Softmax formulations will be investigated:

| Formulation | Principal Operations |
|---|---|
| Direct Softmax | EXP, ADD, DIV |
| Numerically Stabilized Softmax | MAX, SUB, EXP, ADD, DIV |
| Log-Domain Softmax | EXP, ADD, LN, SUB |

The formulations will be evaluated according to numerical stability,
hardware complexity, latency and resource utilization.

### Circuit Sharing

Circuit sharing will be investigated as an architectural approach to
reducing physical hardware duplication through arithmetic circuit reuse.

The evaluation will consider:

- Dedicated arithmetic circuits.
- Parallel computational units.
- Shared arithmetic circuits.
- Multiplexing and scheduling overhead.
- Control logic complexity.
- Latency and throughput trade-offs.

RTL source-code reuse and physical circuit sharing will be treated
as distinct architectural concepts.

## HDL Integration

FloPoCo generates synthesizable VHDL arithmetic cores.

Integration with the existing accelerator may involve:

- Mixed-language VHDL and Verilog/SystemVerilog implementations.
- Verilog/SystemVerilog interface wrappers.
- Translation of generated VHDL into Verilog/SystemVerilog, if required.

Any translated implementation will be verified against the original
generated RTL to establish functional equivalence.

The final integration approach will depend on compatibility with the
available simulation and synthesis tools.

## Verification Methodology

Each arithmetic and numerical conversion unit will be independently
verified using software reference models and automated self-checking
RTL testbenches.

Reference models may be implemented in Python, C++ or another
appropriate numerical computing environment.

Verification will include:

- Exhaustive unary FP16 testing where feasible (65,536 input patterns).
- Directed and randomized multi-input testing.
- Numerical boundary conditions.
- Special floating-point values.
- Overflow and underflow conditions.
- Rounding behavior.
- Lane independence and interface correctness.

Numerical accuracy will be characterized using:

- Absolute error.
- Relative error.
- ULP (Units in the Last Place) error.
- Maximum and mean numerical error.
- Operator-specific rounding specifications.

Functional correctness will be distinguished from numerical
approximation error.

Verification will progress incrementally from individual arithmetic
units to complete nonlinear computational architectures and
accelerator-level integration.

## Hardware Evaluation and Benchmarking

The proposed FP16 architecture will be evaluated against the existing
quantized Softmax implementation under consistent implementation
conditions wherever possible.

### Evaluation Platforms

| Platform | Evaluation Purpose |
|---|---|
| Software reference models | Mathematical and numerical accuracy |
| GHDL | Initial RTL functional verification |
| Cadence Xcelium | Mixed-language and accelerator-level simulation |
| FPGA | Hardware utilization, timing, throughput and power evaluation |
| ASIC (optional) | Technology-specific synthesis and physical PPA evaluation |

### Evaluation Metrics

| Metric | Description |
|---|---|
| Numerical Accuracy | Comparison against software reference results |
| Latency | Time or cycles required to complete a computation |
| Throughput | Computational operations per unit of time |
| Operating Frequency | Timing performance |
| Resource Utilization | LUTs, flip-flops, DSP blocks and memory resources |
| Area | Technology-appropriate hardware implementation cost |
| Power | Estimated or measured power consumption |
| Energy Efficiency | Energy required per computation |

The comparative evaluation will include the overhead introduced by
numerical conversion units, interface logic, control circuitry and
any implemented circuit-sharing mechanisms.

## Optional Research Extensions

The following activities are outside the currently defined primary
project scope and will be considered only after successful completion
of the primary objectives.

### Additional Nonlinear Operations

- FP16 GELU implementation.
- FP16 LayerNorm implementation.
- Circuit sharing across nonlinear Transformer operations.
- Extended Transformer-level numerical accuracy evaluation.
- Evaluation of the impact on overall accelerator PPA.

### ASIC Implementation and Physical Design

- Standard-cell logic synthesis.
- Technology mapping.
- Floorplanning.
- Placement and routing.
- Timing analysis.
- Power estimation.
- Post-layout PPA characterization.
- Potential hard macro development.
- Potential System-on-Chip (SoC) integration.
- Comparative FPGA and ASIC evaluation.

These extensions depend on project progress, remaining development
time, supervisor approval and available laboratory resources.

## Current Progress

### Project Setup

- [x] WSL2 and Ubuntu development environment.
- [x] FloPoCo installation.
- [x] Shared GitHub repository.
- [x] Initial research literature review.
- [x] Initial research proposal draft.
- [ ] Detailed TR-PTQ RTL architecture analysis.

### FP16 Arithmetic Library

- [x] Generate FP16 exponential core.
- [ ] Implement and verify eight-lane exponential module.
- [ ] Develop FP16 exponential software reference model.
- [ ] Complete exponential numerical accuracy evaluation.
- [ ] Generate and verify FP16 logarithm unit.
- [ ] Generate and verify FP16 addition unit.
- [ ] Generate and verify FP16 subtraction unit.
- [ ] Generate and verify FP16 division unit.

### Numerical Conversion

- [ ] Analyze TR-PTQ numerical interfaces.
- [ ] Implement integer-to-FP16 conversion.
- [ ] Implement FP16-to-integer conversion.
- [ ] Verify numerical conversion units.

### Softmax and Integration

- [ ] Evaluate alternative Softmax formulations.
- [ ] Implement FP16 Softmax architecture.
- [ ] Verify FP16 Softmax architecture.
- [ ] Evaluate HDL integration alternatives.
- [ ] Integrate FP16 Softmax into TR-PTQ.
- [ ] Perform accelerator-level verification using Xcelium.

### Hardware Evaluation

- [ ] FPGA synthesis.
- [ ] FPGA implementation.
- [ ] Numerical accuracy benchmarking.
- [ ] Comparative PPA evaluation.
- [ ] Documentation and final analysis.

## Repository Structure

### Current Structure

```text
final-project/
├── exp/
│   ├── rtl/
│   │   └── exp_fp16.vhdl
│   ├── tb/
│   └── sim/
├── README.md
└── .gitignore
```

### Planned Structure

```text
final-project/
├── exp/
├── ln/
├── add/
├── sub/
├── div/
├── conversions/
│   ├── int8_to_fp16/
│   └── fp16_to_int8/
├── softmax/
├── reference_models/
├── integration/
├── benchmarks/
├── docs/
├── scripts/
├── README.md
└── .gitignore
```

Each arithmetic module will generally contain:

```text
module/
├── rtl/
├── tb/
├── sim/
└── README.md
```

The repository structure will evolve according to project requirements.

## Development Tools

### RTL Development

- FloPoCo
- VHDL
- Verilog
- SystemVerilog

### Software Reference Modeling

- Python
- C++
- Other numerical computing tools, where appropriate

### Simulation and Verification

- GHDL
- GTKWave
- Cadence Xcelium (planned)

### Hardware Implementation

- FPGA synthesis and implementation tools (planned)
- ASIC synthesis tools (optional)
- Physical design tools (optional)

### Development Environment

- Visual Studio Code
- WSL2
- Ubuntu
- Git
- GitHub

## Reproducing the FP16 Exponential Core

The initial exponential core was generated using FloPoCo:

```bash
flopoco IEEEFPExp wE=5 wF=10
```

Generated configuration:

| Parameter | Value |
|---|---|
| Exponent width | 5 |
| Fraction width | 10 |
| Guard bits | 4 |
| IEEE floating-point mode | Enabled |
| Architecture | Combinational |
| Target | DummyFPGA |

The generated VHDL is stored at:

```text
exp/rtl/exp_fp16.vhdl
```

FloPoCo is required for generating additional arithmetic cores but
is not required for simulating the already generated VHDL files.

## Research References

1. EnICS Laboratory — TR-PTQ.
   https://github.com/enics-labs/TR-PTQ

2. QUARK: Quantization-Enabled Circuit Sharing for Transformer
   Acceleration by Exploiting Common Patterns in Nonlinear Operations.
   https://arxiv.org/abs/2511.06767

3. FloPoCo — Floating-Point and Arithmetic Core Generation.
   https://www.flopoco.org/

4. IEEE Standard for Floating-Point Arithmetic, IEEE Std 754-2019.

## Project Team

**Students**

- Lior Cohen
- Maayan Jackson

**Project Supervisor**

- Ofek Sharabi

**Academic Supervisor**

- Prof. Adam Teman

**Institution**

Bar-Ilan University  
Faculty of Engineering  
EnICS Laboratory

## Project Status

Active development — preliminary research and arithmetic unit
implementation.

The research scope, milestones and architectural decisions are
subject to supervisor review and may evolve throughout the project.