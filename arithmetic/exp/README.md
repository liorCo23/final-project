# FP16 Exponential Arithmetic Unit

## Overview

This module implements an approximation to the exponential function:

$$
R=e^X
$$

The module is intended for reuse within FP16 nonlinear computational
architectures, particularly numerically stabilized Softmax.

## Hardware Architecture

The original FloPoCo-generated combinational VHDL core is retained:

- Core entity: `IEEEFPExp_5_10_comb_uid2`
- Exponent width: 5 bits
- Fraction width: 10 bits
- Numerical representation: IEEE 754 binary16
- Architecture: Combinational

The [SystemVerilog parallel wrapper](rtl/exp_fp16x8.sv) instantiates
multiple independent exponential cores.

The `LANES` parameter defaults to eight.

Each lane accepts one 16-bit FP16 input and produces one 16-bit FP16
output. With eight lanes, the aggregate input and output widths are
128 bits.

Lane 0 occupies the least significant 16-bit slice.

![EXP architecture](docs/diagrams/hardware/exp_fp16_overall%20architecture.png)

## RTL Sources

| File | Purpose |
|---|---|
| [exp_fp16.vhdl](rtl/exp_fp16.vhdl) | Original FloPoCo exponential core |
| [exp_fp16x8.sv](rtl/exp_fp16x8.sv) | Parameterized SystemVerilog wrapper |
| [exp_fp16x8.vhdl](rtl/exp_fp16x8.vhdl) | Original VHDL parallel baseline wrapper |

## Verification

The module is verified using three self-checking SystemVerilog
testbenches:

| Testbench | Purpose |
|---|---|
| [tb_exp_fp16.sv](tb/tb_exp_fp16.sv) | Scalar smoke testing |
| [tb_exp_fp16x8.sv](tb/tb_exp_fp16x8.sv) | Parallel lane functional testing |
| [tb_exp_fp16x8_vectors.sv](tb/tb_exp_fp16x8_vectors.sv) | Exhaustive numerical verification |

The original GHDL verification environment is preserved as an
independent hardware baseline.

## Reproduce Verification

Execute the following commands from the repository root.

### GHDL baseline

Requirements include Python 3.10+ and GHDL with VHDL-2008
and Synopsys package support.

```bash
bash arithmetic/exp/verify/run.sh
```

The generated baseline artifacts are stored in:

```text
arithmetic/exp/build/exp8/
```

The current strict baseline verification is expected to report
numerical mismatches and return exit code 1.

### XSim regression verification

The tested environment uses WSL2 Ubuntu and Windows Vivado
2024.2.0.

An existing GHDL baseline is required.

```bash
./arithmetic/exp/verify/run_xsim.sh --mode regression
```

For strict verification:

```bash
./arithmetic/exp/verify/run_xsim.sh --mode strict
```

For command-line usage:

```bash
./arithmetic/exp/verify/run_xsim.sh --help
```

## Verification Results

| Metric | Result |
|---|---:|
| Scalar smoke tests | 7/7 |
| Parallel smoke tests | 8/8 |
| Test vectors | 8,198 |
| Output comparisons | 65,584 |
| Strict numerical matches | 63,789 |
| Strict numerical mismatches | 1,795 |
| Strict match rate | 97.263% |
| Maximum observed finite ULP distance | 1 |
| GHDL–XSim output equivalence | 100% |

## Current Limitations

- Correct rounding is not achieved for every FP16 input.
- The observed one-step ULP distance is an experimental result,
  not a general hardware accuracy guarantee.
- Exhaustive coverage applies across lanes collectively, not
  independently to every lane or all parallel input combinations.
- Functional simulation does not establish physical propagation
  delay, operating frequency, area or power.
- Formal comparative hardware benchmarking remains future work.

## Documentation

- [Detailed verification methodology](verify/README.md)
- [Technical documentation and diagrams](docs/README.md)
- [Hardware architecture diagrams](docs/diagrams/hardware/)
- [Testbench diagrams](docs/diagrams/testbenches/)

## Development Status

The initial EXP hardware implementation and automated verification
workflow have been established.

Further development will focus on numerical accuracy improvements,
reusable verification infrastructure, hardware implementation
evaluation and integration into FP16 Softmax.