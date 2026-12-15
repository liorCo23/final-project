# Vivado Development Environment Verification

**Status:** Completed successfully

**Date:** December 15, 2026

**Tool:** AMD Vivado 2024.2

**Project:** Precision–Efficiency Trade-offs in Hardware Nonlinear Operators for Quantized AI Accelerators

## 1. Objective

The purpose of this experiment was to verify the functionality of the existing Vivado installation and its suitability for the project's FPGA development workflow.

A previously generated combinational FP16 exponential operator was used as a test design to exercise the synthesis, implementation, timing analysis and power estimation capabilities of Vivado.

**This experiment is strictly a development environment verification procedure and does not constitute formal research benchmarking.**

## 2. Experimental Configuration

| Parameter | Configuration |
|---|---|
| Vivado version | 2024.2 |
| Host operating system | Windows |
| RTL development environment | WSL2 / Ubuntu |
| Hardware description language | VHDL |
| RTL generator | FloPoCo |
| Test operator | FP16 exponential |
| Top-level entity | `IEEEFPExp_5_10_comb_uid2` |
| Architecture | Combinational |
| Target FPGA | `xc7a100tcsg324-1` |
| FPGA family | Artix-7 |
| Experimental maximum delay | 30 ns |

The FPGA device and timing constraint were selected solely for environment verification purposes and are not official project specifications.

## 3. Verified Capabilities

- [x] Vivado installation and launch
- [x] Tcl Console functionality
- [x] FPGA device availability
- [x] Synthesis licensing
- [x] Implementation licensing
- [x] Access to RTL source files stored in WSL
- [x] VHDL source compilation and synthesis
- [x] Logic optimization
- [x] Physical placement
- [x] Physical routing
- [x] Static timing analysis
- [x] Resource utilization reporting
- [x] Power estimation
- [x] Physical implementation visualization
- [x] Report generation and export
- [x] Design checkpoint generation

## 4. Verification Flow

The following Vivado commands were used during the verification procedure:

```tcl
read_vhdl <path_to_exp_fp16.vhdl>

synth_design -top IEEEFPExp_5_10_comb_uid2 \
             -part xc7a100tcsg324-1

report_utilization

set_max_delay 30.000 -from [all_inputs] -to [all_outputs]

opt_design
place_design
route_design

report_route_status
report_utilization
report_timing_summary
report_timing -from [all_inputs] -to [all_outputs]
```

For preliminary power estimation, a virtual clock and illustrative input switching activity were subsequently specified:

```tcl
create_clock -name exp_virtual_clk -period 30.000

set_switching_activity \
    -static_probability 0.5 \
    -toggle_rate 50.0 \
    [all_inputs]

report_power
```

These commands describe the verification procedure rather than an official benchmarking methodology.

A reusable Tcl script is available in
[verify_environment.tcl](verify_environment.tcl).

The script reconstructs the environment verification procedure
using repository-relative paths and automatically exports the
implementation reports and routed design checkpoint.

Regenerated outputs are stored in a separate, Git-ignored
`generated/` directory to preserve the original verification
reports.

### Post-Reorganization Validation

The Tcl script was successfully revalidated on December 15, 2026,
following the repository directory reorganization.

The updated script successfully loaded the relocated FP16 exponential
RTL source and completed synthesis, placement, routing, timing
analysis, power estimation, report export and checkpoint generation.

The reported resource utilization and timing results reproduced
the corresponding results of the original manual verification run.

## 5. Observed Implementation Results

### Resource Utilization

| Resource | Post-Synthesis | Post-Route |
|---|---:|---:|
| LUTs | 412 | 436 |
| Occupied slices | — | 131 |
| Flip-flops | 0 | 0 |
| DSP blocks | 0 | 0 |
| BRAM | 0 | 0 |
| I/O blocks | 32 | 32 |

### Timing Analysis

| Metric | Result |
|---|---:|
| Post-synthesis propagation delay | 28.615 ns |
| Post-placement propagation delay | 29.389 ns |
| Post-route propagation delay | 30.919 ns |
| Experimental timing constraint | 30.000 ns |
| Worst Negative Slack (WNS) | -0.919 ns |
| Total Negative Slack (TNS) | -11.471 ns |
| Failing timing endpoints | 15 |
| Routing errors | 0 |

Although the experimental timing constraint was not met, synthesis, placement, routing and timing analysis were all executed successfully.

Timing closure was not required for the environment verification objective.

### Power Estimation

| Metric | Reported Estimate |
|---|---:|
| Total on-chip power | 100 mW |
| Device static power | 91 mW |
| Dynamic power | 9 mW |
| Slice logic power | 2 mW |
| Signal power | 3 mW |
| I/O power | 4 mW |
| Confidence level | Medium |

The initial power analysis produced an unreliable estimate due to missing activity assumptions. Explicit input switching activity and a virtual clock were subsequently introduced to verify the power estimation workflow.

The resulting estimates are vectorless, workload-dependent and unvalidated. They must not be interpreted as measured hardware power consumption or formal research results.

## 6. Physical Implementation Visualization

The following screenshots document the implemented test design within the Vivado FPGA device model.

### 6.1 Detailed Physical Mapping

![Detailed physical mapping](figures/exp_fp16_physical_mapping_detail.png)

Detailed view of synthesized logic primitives mapped onto physical FPGA resources.

### 6.2 Localized Implementation View

![Localized implementation](figures/exp_fp16_localized_implementation.png)

Localized device view showing the placement and highlighted connectivity of the test design.

### 6.3 Full FPGA Device View

![Full FPGA device view](figures/exp_fp16_full_device_view.png)

Full device view providing physical context for the highlighted implementation.

These screenshots represent the implemented design within Vivado and do not constitute evidence of execution on a physical FPGA board.

## 7. Generated Reports

| Report | Description |
|---|---|
| [Resource Utilization](reports/utilization_post_route.rpt) | Post-route FPGA resource utilization |
| [Timing Summary](reports/timing_summary_post_route.rpt) | Post-route timing analysis summary |
| [Timing Paths](reports/timing_paths_post_route.rpt) | Detailed critical timing paths |
| [Routing Status](reports/route_status.rpt) | Routing completeness and error status |
| [Power Estimation](reports/power_post_route.rpt) | Preliminary vectorless power estimation |

A routed design checkpoint was also generated and retained locally:

```text
exp_post_route.dcp
```

The checkpoint is excluded from version control because it is a generated binary artifact.

Report headers have been sanitized to remove personal machine information
and replace absolute local paths with repository-relative paths.
Line endings and trailing whitespace have also been normalized for
Linux compatibility. All technical results remain unchanged.

## 8. Limitations

- The target FPGA is not an officially selected project device.
- The timing constraint is illustrative and does not represent accelerator requirements.
- The switching activity assumptions are not derived from representative neural network workloads.
- The effective input transition rates have not been independently validated.
- Numerical correctness was not established as part of this experiment.
- No FPGA bitstream generation or physical board deployment was performed.
- The observed implementation results are not formal research benchmarks.

## 9. Conclusion

The existing Vivado 2024.2 installation was successfully verified for the FPGA development workflow.

All intended synthesis, implementation, analysis, visualization and report-generation capabilities were exercised successfully.

No installation upgrade or reinstallation was required.

Formal hardware characterization and architectural comparisons will be conducted separately under the project's established benchmarking methodology.