# Precision–Efficiency Trade-offs in Hardware Nonlinear Operators for Quantized AI Accelerators

## Project Overview

**B.Sc. Electrical Engineering Final Project | 2026–2027**  
Bar-Ilan University | Faculty of Engineering | EnICS Laboratory

This project investigates precision–efficiency trade-offs in hardware
nonlinear operators for quantized AI accelerators.

The research focuses on the relationship between numerical precision,
arithmetic architecture, numerical accuracy, and power, performance
and area (PPA).

Softmax serves as the primary case study, through the development,
verification and integration of an FP16-based implementation into
an existing INT8-based Transformer hardware accelerator.

The project encompasses computer architecture, computer arithmetic,
RTL design, functional verification, hardware integration, logic
synthesis, FPGA implementation and comparative benchmarking.

---

## Research Question

**How do numerical precision and arithmetic architecture affect the
accuracy, power, performance and area (PPA) of hardware nonlinear
operators in quantized AI accelerators?**

The investigation will focus on Softmax as the primary case study,
comparing an FP16-based implementation against the existing quantized
implementation within TR-PTQ and examining opportunities for improving
hardware efficiency through circuit sharing.

---

## Reference Architecture

The existing EnICS TR-PTQ quantized Transformer accelerator serves
as the reference architecture and comparison baseline.

**Reference repository:**  
https://github.com/enics-labs/TR-PTQ

The proposed architecture aims to preserve the following components
wherever possible:

- INT8-based linear computational architecture.
- Matrix multiplication and accumulation units.
- Memory organization.
- Computational dataflow.
- Existing control architecture.

The primary architectural modifications include:

- FP16-based Softmax computation.
- Reusable FP16 arithmetic units.
- Bidirectional numerical conversion units.
- Required interface and control logic.
- Investigation of circuit-sharing opportunities within Softmax.

Minimizing unrelated architectural modifications enables a controlled
comparison between the existing and proposed implementations.

The exact numerical formats, intermediate signal widths, quantization
parameters and integration interfaces will be determined through
analysis of the existing TR-PTQ RTL.

---

## Primary Project Objectives

- Analyze the existing TR-PTQ accelerator architecture.
- Develop a reusable library of verified FP16 arithmetic units.
- Implement and verify bidirectional INT8 and FP16 conversion units.
- Develop independent software reference models.
- Implement automated self-checking RTL testbenches.
- Investigate numerically stabilized Softmax formulations.
- Investigate parallel, dedicated and circuit-sharing architectures.
- Implement and integrate an FP16 Softmax architecture into TR-PTQ.
- Perform functional verification using GHDL and Cadence Xcelium.
- Perform synthesis, FPGA implementation and benchmarking.
- Characterize precision–efficiency trade-offs through comparative
  numerical accuracy and PPA evaluation.
- Document the developed architectures, verification methodology
  and experimental results.

---

## FP16 Arithmetic Library

A reusable library of independently verified FP16 arithmetic units
will be developed to support nonlinear computational architectures.

### Planned Arithmetic Units

| Unit | Mathematical Operation |
|---|---|
| EXP | Exponential — e^x |
| LN | Natural logarithm — ln(x) |
| ADD | Addition — a + b |
| SUB | Subtraction — a - b |
| DIV | Division — a / b |

Additional arithmetic units may be introduced according to the
requirements of the selected computational architecture.

The arithmetic cores will target the IEEE 754 binary16 numerical
representation, with numerical-format adaptation where required.

### Arithmetic Development Methodology

Each arithmetic unit will follow a consistent development process:

1. Mathematical and numerical specification.
2. Investigation of available FloPoCo operators.
3. Arithmetic core generation.
4. RTL wrapper implementation.
5. Independent software reference model development.
6. Test vector generation.
7. Self-checking testbench implementation.
8. Functional verification.
9. Numerical accuracy characterization.
10. Mixed-language HDL integration.
11. Synthesis and hardware performance evaluation.

The development methodology established for the FP16 exponential
unit will subsequently be applied to the remaining arithmetic units.

---

## Numerical Conversion Units

Dedicated numerical conversion units will enable communication
between the existing quantized computational datapath and the FP16
nonlinear computational subsystem.

| Conversion | Purpose |
|---|---|
| INT8 to FP16 | Convert quantized numerical representations to FP16 |
| FP16 to INT8 | Convert FP16 results back to quantized representations |

The conversion units will account for the actual numerical formats
and quantization scheme employed by TR-PTQ, including:

- Scaling factors.
- Rounding behavior.
- Saturation.
- Zero-point correction, where applicable.
- Intermediate signal widths.
- Overflow and underflow behavior.

Numerical format conversion and quantization/dequantization will be
treated as distinct concepts where appropriate.

Each conversion unit will be independently verified using software
reference models and self-checking testbenches.

The numerical effects and hardware overhead introduced by these
conversions will be included in the comparative evaluation.

---

## Proposed Softmax Architecture

The conceptual mixed-precision computational path is:

```text
Existing quantized datapath
             |
             v
Integer-to-FP16 conversion
             |
             v
Numerically stabilized
      FP16 Softmax
             |
             v
FP16-to-integer conversion
             |
             v
Existing quantized datapath
```

The exact computational interfaces and intermediate numerical
representations will be determined through TR-PTQ architectural analysis.

### Numerical Stabilization

Following supervisor guidance, the project will exclusively investigate
numerically stabilized Softmax formulations.

The maximum input value will be subtracted before exponentiation
to reduce the risk of numerical overflow.

Let:

```math
m = \max_j(x_j)
```

### Alternative 1 — Numerically Stabilized Softmax

```math
y_i =
\frac{e^{x_i-m}}
{\sum_{j=1}^{N}e^{x_j-m}}
```

Required arithmetic operations:

- Maximum-value detection.
- Subtraction.
- Exponentiation.
- Summation.
- Division.

### Alternative 2 — Numerically Stabilized Log-Domain Softmax

```math
y_i =
\exp\left(
(x_i-m)-\ln\left(\sum_{j=1}^{N}e^{x_j-m}\right)
\right)
```

Required arithmetic operations:

- Maximum-value detection.
- Subtraction.
- Exponentiation.
- Summation.
- Natural logarithm.
- Final exponentiation.

The logarithmic formulation eliminates the requirement for an explicit
division operation but introduces additional arithmetic stages.

Both formulations will be investigated according to their numerical
accuracy, numerical stability, hardware complexity, computational
latency and PPA characteristics.

### Circuit Sharing

Circuit sharing will be investigated as an architectural approach
to reducing physical hardware duplication by reusing arithmetic
circuits across computational stages.

The investigation will consider:

- Dedicated arithmetic circuits.
- Parallel arithmetic architectures.
- Shared arithmetic resources.
- Multiplexing overhead.
- Control logic complexity.
- Computational scheduling.
- Latency and throughput trade-offs.
- Hardware resource utilization.

RTL source-code reuse and physical circuit sharing will be treated
as distinct architectural concepts.

Circuit sharing across different nonlinear functions remains an
optional research extension.

---

## HDL Integration

FloPoCo generates synthesizable VHDL arithmetic cores.

Following supervisor guidance, the generated VHDL cores will be
retained and integrated using Verilog/SystemVerilog wrappers.

Cadence Xcelium will support mixed-language simulation and
accelerator-level functional verification.

The planned HDL architecture is:

```text
Verilog / SystemVerilog wrapper
               |
               v
     FloPoCo-generated VHDL
          arithmetic core
```

VHDL-to-Verilog translation is not part of the planned integration flow.

### Current Mixed-Language Verification Environment

The initial FP16 exponential implementation was independently
verified using GHDL.

AMD Vivado XSim 2024.2 is currently used for local mixed-language
simulation, combining FloPoCo-generated VHDL arithmetic cores
with SystemVerilog wrappers and self-checking testbenches.

The original GHDL implementation is retained as a hardware
verification baseline.

Bit-exact equivalence between GHDL and XSim has been established
across 65,584 EXP output comparisons.

Cadence Xcelium remains a planned environment for additional
mixed-language verification and accelerator-level integration,
subject to available laboratory resources.

---

## Verification Methodology

Each arithmetic and numerical conversion unit will be independently
verified using software reference models and automated self-checking
RTL testbenches.

Software reference models may be implemented in Python, C++ or another
appropriate numerical computing environment.

### Verification Flow

```text
                     Test vectors
                    /            \
                   v              v
          Software reference    RTL design
                 model             (DUT)
                   |                |
                   v                v
            Expected result    Actual result
                    \            /
                     v          v
                    Comparison
                         |
                         v
                Verification results
```

### Verification Coverage

| Component | Verification Approach |
|---|---|
| Unary FP16 operators | Exhaustive testing where feasible |
| Binary FP16 operators | Directed, randomized and boundary-condition testing |
| Numerical conversion units | Exhaustive testing where feasible for fixed configurations |
| Parallel arithmetic modules | Lane independence and interface verification |
| Softmax | Vector-level functional and numerical verification |
| Integrated accelerator | Accelerator-level functional verification |

A unary FP16 operator has 65,536 possible input bit patterns.

A binary FP16 operator has 4,294,967,296 possible input combinations.

Verification will include:

- Representative numerical values.
- Directed corner cases.
- Randomized inputs.
- Numerical boundary conditions.
- Positive and negative zero.
- Normal and subnormal values.
- Infinity and NaN handling.
- Overflow and underflow behavior.
- Operator-specific rounding behavior.
- Interface correctness.

Special floating-point values will be evaluated according to the
specification of each arithmetic operator.

### Numerical Accuracy Metrics

- Absolute error.
- Relative error.
- ULP (unit in the last place) error.
- Maximum numerical error.
- Mean numerical error.
- Operator-specific rounding compliance.
- Softmax normalization error, where applicable.

Functional correctness will be distinguished from numerical
approximation error.

Verification will progress incrementally from individual arithmetic
units and conversion units to the complete Softmax architecture and
accelerator-level integration.

---

## Hardware Implementation and Benchmarking

The proposed FP16 Softmax architecture and the existing quantized
baseline will be evaluated under consistent implementation conditions
wherever possible.

The comparative analysis will characterize the trade-offs between
numerical accuracy and hardware implementation cost.

### Evaluation Environments

| Environment | Evaluation Purpose |
|---|---|
| Python / C++ | Mathematical and numerical reference modeling |
| GHDL | Initial VHDL functional verification |
| GTKWave | Waveform inspection and debugging |
| Cadence Xcelium | Mixed-language and accelerator-level simulation |
| AMD Vivado (verified local installation) | FPGA synthesis, implementation, timing analysis, resource utilization and power estimation |
| AMD Vivado XSim 2024.2 | Local mixed-language RTL simulation and functional verification |
| FPGA | Hardware evaluation and experimental validation |
| ASIC (optional) | Technology-specific synthesis and physical implementation |

### Evaluation Metrics

| Metric | Description |
|---|---|
| Numerical Accuracy | Error relative to software reference results |
| Latency | Time or clock cycles required to complete a computation |
| Throughput | Number of computations completed per unit of time |
| Operating Frequency | Timing performance |
| Resource Utilization | LUTs, flip-flops, DSP blocks and memory resources |
| Area | Technology-appropriate hardware implementation cost |
| Power | Estimated or measured power consumption |
| Energy Efficiency | Energy required per computation |

The comparative evaluation will include the overhead introduced by:

- Numerical conversion units.
- Arithmetic units.
- Interface logic.
- Control circuitry.
- Multiplexing and scheduling mechanisms.
- Implemented circuit-sharing mechanisms.

Xcelium will support functional verification and cycle-level
performance analysis, while synthesis and FPGA implementation
will provide hardware resource, timing and power estimates.

Where suitable models and infrastructure are available, the effect
on Transformer inference accuracy may also be investigated.

---

## Optional Research Extensions

The following activities are outside the currently defined primary
project scope and will only be considered after successful completion
of the primary objectives.

### Additional Nonlinear Operators

- FP16 GELU implementation.
- FP16 LayerNorm implementation.
- Circuit sharing across nonlinear Transformer operators.
- Extended Transformer-level numerical accuracy evaluation.
- Evaluation of the impact on overall accelerator PPA.

### ASIC Implementation and Physical Design

- Standard-cell logic synthesis.
- Technology mapping.
- Floorplanning.
- Placement.
- Clock-tree synthesis, where applicable.
- Routing.
- Static timing analysis.
- Power estimation.
- Post-layout PPA characterization.
- Potential hard macro development.
- Potential System-on-Chip (SoC) integration.
- Comparative FPGA and ASIC evaluation.

These extensions would enable investigation of architectural
trade-offs across FPGA and ASIC technologies while covering
additional stages of the digital VLSI development flow.

Comparisons will account for differences in implementation
technology, hardware resources, timing constraints and power
estimation methodologies.

All extensions are subject to remaining development time,
supervisor approval and available laboratory resources.

---

## Project Roadmap

The project follows an incremental development methodology.

| Period | Milestone |
|---|---|
| Nov–Dec 2026 | Literature review, TR-PTQ architecture analysis and FloPoCo setup |
| Dec 2026–Jan 2027 | FP16 arithmetic development and verification |
| Jan–Feb 2027 | Numerical conversion unit development and verification |
| Feb–Mar 2027 | FP16 Softmax architecture and implementation |
| Mar–Apr 2027 | TR-PTQ integration and Xcelium verification |
| Apr–May 2027 | FPGA implementation and benchmarking |
| May–Jul 2027 | Comparative evaluation and final documentation |
| Time permitting | Optional research extensions |

The proposed timeline and division of responsibilities may be
adjusted based on project progress, individual availability
and technical requirements.

Both students collaborate through this shared GitHub repository.

Development, verification and experimental results will be
documented throughout the project.

---

## Academic Reports

Official academic deliverables submitted through Lamda are
organized separately from technical development documentation.

See the [Academic Reports](reports/) directory.

| Deliverable | Version | Submission Date | Due Date | Status |
|---|---|---|---|---|
| Research Proposal | V1.0 | 14-12-2026 | 15-12-2026 | Submitted |
| Interim Report | TBD | TBD | 11-03-2027 | Planned |
| Short Summary Report (Abstract) | TBD | TBD | 25-05-2027 | Planned |
| Presentation Slides for the Oral Exam | TBD | TBD | 17-06-2027 | Planned |
| Research Poster | TBD | TBD | 17-06-2027 | Planned |
| Final Project Report (Research Book) | TBD | TBD | 31-07-2027 | Planned |

The research proposal was reviewed by the project supervisor,
revised according to his feedback and submitted through Lamda
on December 14, 2026.

The submitted proposal establishes the research scope and
planned development methodology.

---

## Current Progress

### Academic Milestones

- [x] Establish official project title.
- [x] Define primary and optional research objectives.
- [x] Prepare research proposal.
- [x] Complete supervisor review.
- [x] Incorporate supervisor corrections.
- [x] Submit Research Proposal V1.0 through Lamda.
- [ ] Receive research proposal grade.
- [ ] Submit Interim Report (11-03-2027).
- [ ] Submit Short Summary Report — Abstract (25-05-2027).
- [ ] Submit Presentation Slides for the Oral Exam (17-06-2027).
- [ ] Submit Research Poster (17-06-2027).
- [ ] Submit Final Project Report — Research Book (31-07-2027).

### Development Environment

- [x] Configure WSL2 and Ubuntu.
- [x] Configure VS Code development environment.
- [x] Install and compile FloPoCo.
- [x] Establish shared GitHub repository.
- [x] Generate initial FP16 exponential core.
- [x] Install and verify GNU Make on Lior's local workstation.
- [x] Install Universal Ctags for RTL source-code navigation on Lior's local workstation.
- [x] Verify Lior's local AMD Vivado 2024.2 installation using an example FP16 RTL design.
- [x] Verify Vivado synthesis, placement, routing, timing analysis,
      resource utilization and power estimation capabilities.
- [x] Document Vivado development environment verification.
- [ ] Confirm available simulation, synthesis and implementation tools on the Faculty of Engineering servers.
- [ ] Establish a consistent hardware implementation and benchmarking workflow.
- [ ] Complete detailed TR-PTQ architecture analysis.

The local Vivado installation was successfully verified using the
FloPoCo-generated FP16 exponential core as a test design.

This experiment served exclusively as development environment
verification and does not constitute formal research benchmarking.

Detailed documentation, implementation reports and physical
implementation screenshots are available in
[Vivado Environment Verification](docs/environment_verification/vivado/README.md).

The development workflow will also utilize the Faculty of
Engineering's computing infrastructure, subject to confirmation
of the available EDA tools and project requirements.

### FP16 Arithmetic Library

| Arithmetic Unit | Current Development Status |
|---|---|
| [EXP](arithmetic/exp/) | RTL implementation and exhaustive functional verification completed; strict numerical mismatches remain |
| [LN](arithmetic/ln/) | Development planned |
| [ADD](arithmetic/add/) | Development planned |
| [SUB](arithmetic/sub/) | Development planned |
| [DIV](arithmetic/div/) | Development planned |

#### FP16 Exponential Verification Milestone

The initial FP16 exponential implementation includes:

- FloPoCo-generated combinational VHDL arithmetic core.
- Parameterized SystemVerilog parallel wrapper.
- Scalar, parallel and exhaustive self-checking testbenches.
- Exhaustive coverage of all 65,536 binary16 input encodings
  across the eight hardware lanes collectively.
- Independent Python numerical reference and analysis.
- Automated mixed-language XSim verification.
- Bit-exact GHDL–XSim output equivalence.
- Strict and regression verification policies.
- Configurable terminal verbosity and concise verification stage reporting.
- Detailed scalar and parallel smoke-test vector presentation.
- Grouped exhaustive numerical failure presentation.
- Consolidated diagnostic logging with safe redundant log cleanup.
- Shared arithmetic verification libraries.
- Sequential, operator-specific experiment identification.
- Persistent experiment sequence counters and concurrent allocation protection.
- Byte-exact numerical dataset reproducibility across verification configurations.
- Isolated simulation workspaces and experiment history preservation.
- Source and baseline SHA-256 fingerprints.
- Persistent text and JSON verification reports.
- Automated verification software unit and integration tests.

| Verification Metric | Recorded Result |
|---|---:|
| Test vectors | 8,198 |
| Output comparisons | 65,584 |
| Strict numerical matches | 63,789 |
| Strict numerical mismatches | 1,795 |
| Strict numerical match rate | 97.263% |
| Maximum observed finite ULP distance | 1 |
| GHDL–XSim output equivalence | 100% |
| Passing automated software tests | 167 |
| Persistent artifacts per completed experiment | 6 |
| Consolidated diagnostic logs per completed experiment | 1 |

The current implementation reproduces the original hardware
baseline exactly. However, strict correctly rounded numerical
agreement remains unmet for some inputs.

These results establish a functional verification baseline,
not a formal accuracy guarantee or completed PPA evaluation.

See the [EXP module documentation](arithmetic/exp/README.md)
and the [detailed verification report](arithmetic/exp/verify/README.md).

#### Next Development Activities

- Evaluate opportunities for improving EXP numerical accuracy.
- Extend the shared verification infrastructure to additional arithmetic units.
- Develop and verify the remaining FP16 arithmetic units.
- Perform hardware synthesis and implementation benchmarking.
- Evaluate numerical accuracy, resource utilization, power and performance trade-offs.
### Numerical Conversion and Integration

- [ ] Analyze TR-PTQ numerical interfaces.
- [ ] Develop and verify numerical conversion units.
- [ ] Evaluate numerically stabilized Softmax formulations.
- [ ] Implement FP16 Softmax.
- [ ] Verify FP16 Softmax.
- [ ] Implement mixed-language integration.
- [ ] Integrate FP16 Softmax into TR-PTQ.
- [ ] Perform accelerator-level verification.

### Hardware Evaluation

- [ ] Complete synthesis.
- [ ] Perform FPGA implementation.
- [ ] Characterize numerical accuracy.
- [ ] Evaluate hardware resource utilization.
- [ ] Perform comparative PPA analysis.
- [ ] Document experimental results.

Optional research extensions are not included in the primary
completion checklist.

---

## Repository Structure

The repository will evolve throughout the project.

### Repository Organization

```text
final-project/
├── arithmetic/
│   ├── common/
│   ├── add/
│   ├── div/
│   ├── exp/
│   ├── ln/
│   └── sub/
├── converters/
│   ├── int8_to_fp16/
│   └── fp16_to_int8/
├── nonlinear_operators/
│   └── softmax/
├── reference_models/
├── integration/
├── benchmarks/
├── docs/
├── reports/
│   ├── README.md
│   ├── research_proposal/
│   ├── interim_report/
│   ├── abstract_report/
│   ├── research_poster/
│   ├── report_presentation/
│   └── research_book/
├── scripts/
├── README.md
├── .gitattributes
└── .gitignore
```

Individual arithmetic modules will generally follow the structure:

```text
module/
├── rtl/
├── tb/
├── sim/
├── verify/
├── docs/
└── README.md
```

### Directory Purposes

| Directory | Purpose |
|---|---|
| arithmetic/ | Reusable hardware arithmetic units |
| arithmetic/add/ | FP16 addition arithmetic |
| arithmetic/div/ | FP16 division arithmetic |
| arithmetic/exp/ | FP16 exponential arithmetic |
| arithmetic/ln/ | FP16 natural logarithm arithmetic |
| arithmetic/sub/ | FP16 subtraction arithmetic |
| converters/ | Numerical conversion and quantization hardware |
| nonlinear_operators/ | Complete nonlinear neural-network hardware architectures |
| nonlinear_operators/softmax/ | FP16 Softmax computational architectures |
| reference_models/ | Independent software reference models for functional verification and numerical accuracy evaluation |
| integration/ | Accelerator integration RTL |
| benchmarks/ | Formal numerical and hardware evaluation results |
| docs/ | Technical documentation, environment verification and architectural decisions |
| reports/ | Official academic deliverables |
| scripts/ | Development, verification and automation scripts |

Directories will be introduced as the corresponding development
activities progress.

---

## Development Tools

### RTL Development

- FloPoCo
- VHDL
- Verilog
- SystemVerilog

### Software Reference Modeling

- Python
- C++
- Additional numerical computing tools where appropriate

### Simulation and Verification

- GHDL
- GTKWave
- Cadence Xcelium

### Hardware Implementation

- AMD Vivado 2024.2 (verified on Lior's local workstation)
- EDA synthesis and implementation tools available on the Faculty of Engineering servers (to be confirmed)
- ASIC synthesis tools (optional)
- Physical design tools (optional)

### Development Environment

- Visual Studio Code
- WSL2
- Ubuntu
- Git
- GitHub
- GNU Make 4.4.1
- Universal Ctags 6.2.1

---

## Reproducing the Initial FP16 Exponential Core

The initial IEEE 754 binary16 exponential core was generated
using FloPoCo:

```bash
flopoco IEEEFPExp wE=5 wF=10
```

### Generated Configuration

| Parameter | Value |
|---|---|
| Exponent width | 5 bits |
| Fraction width | 10 bits |
| Guard bits | 4 |
| IEEE floating-point mode | Enabled |
| Architecture | Combinational |
| Target | DummyFPGA |

The original generated VHDL is available in the exponential
module RTL directory:

```text
arithmetic/exp/rtl/exp_fp16.vhdl
```

FloPoCo is required for generating additional arithmetic cores
but is not required for simulating already generated VHDL files.

FloPoCo-generated timing estimates are preliminary and must not
be treated as measured FPGA or ASIC implementation results.

---

## Research References

1. EnICS Laboratory — TR-PTQ.  
   https://github.com/enics-labs/TR-PTQ

2. QUARK: Quantization-Enabled Circuit Sharing for Transformer
   Acceleration by Exploiting Common Patterns in Nonlinear Operations.  
   https://arxiv.org/abs/2511.06767

3. FloPoCo — Floating-Point and Arithmetic Core Generation.  
   https://www.flopoco.org/

4. IEEE Standard for Floating-Point Arithmetic,
   IEEE Std 754-2019.

---

## Project Team

### Students

- Lior Cohen
- Maayan Jackson

### Project Supervisor

- Ofek Sharabi

### Academic Supervisor

- Prof. Adam Teman

### Institution

Bar-Ilan University  
Faculty of Engineering  
EnICS Laboratory

---

## Project Status

**Active Development — Research Proposal Submitted**

The project has completed its initial academic milestone and
is progressing through arithmetic unit development, functional
verification and architectural investigation.

Development environment preparation is ongoing across local
workstations and the Faculty of Engineering's computing infrastructure.

Lior's local development environment has been extended through
the installation of GNU Make and Universal Ctags, and the successful
verification of AMD Vivado 2024.2 using an example FP16 RTL design.

Vivado synthesis, placement, routing, timing analysis, resource
utilization reporting, power estimation and physical implementation
visualization capabilities have been successfully exercised.

The local Vivado verification procedure is documented in
[Vivado Environment Verification](docs/environment_verification/vivado/README.md)
and is separate from formal research benchmarking.

The simulation, synthesis and implementation tools available through
the Faculty of Engineering's computing infrastructure, as well as
the final hardware implementation workflow, remain to be confirmed.

The research scope, implementation decisions, timeline and
division of responsibilities may evolve according to project
progress, experimental findings and supervisor guidance.
