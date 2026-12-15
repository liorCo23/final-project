# ============================================================
# Vivado Development Environment Verification
# ============================================================
#
# Project:
# Precision-Efficiency Trade-offs in Hardware Nonlinear
# Operators for Quantized AI Accelerators
#
# Tool: AMD Vivado 2024.2
# Verification date: December 15, 2026
#
# Purpose:
# Verify the Vivado synthesis, implementation, timing analysis,
# resource utilization and power estimation capabilities using
# a FloPoCo-generated FP16 exponential operator.
#
# This script is NOT a formal research benchmarking flow.
# ============================================================


# ============================================================
# 1. Configuration
# ============================================================

set script_dir [file dirname [file normalize [info script]]]
set repo_root [file normalize [file join $script_dir ../../..]]

set rtl_file [file join $repo_root arithmetic exp rtl exp_fp16.vhdl]
set top_entity IEEEFPExp_5_10_comb_uid2
set fpga_part xc7a100tcsg324-1
set max_delay 30.000

# Keep reproduced reports separate from the original reports.
set output_dir [file join $script_dir generated]
file mkdir $output_dir


# ============================================================
# 2. Read RTL source
# ============================================================

read_vhdl $rtl_file


# ============================================================
# 3. Logic synthesis
# ============================================================

synth_design -top $top_entity -part $fpga_part

report_utilization
report_timing -from [all_inputs] -to [all_outputs]


# ============================================================
# 4. Experimental timing constraint
# ============================================================

set_max_delay $max_delay -from [all_inputs] -to [all_outputs]


# ============================================================
# 5. Logic optimization
# ============================================================

opt_design


# ============================================================
# 6. Physical placement
# ============================================================

place_design

report_utilization
report_timing -from [all_inputs] -to [all_outputs]


# ============================================================
# 7. Physical routing
# ============================================================

route_design

report_route_status
report_utilization
report_timing_summary
report_timing -from [all_inputs] -to [all_outputs]


# ============================================================
# 8. Preliminary power estimation
# ============================================================

# Illustrative activity assumptions only.
# Not derived from representative neural network workloads.

create_clock -name exp_virtual_clk -period $max_delay

set_switching_activity \
    -static_probability 0.5 \
    -toggle_rate 50.0 \
    [all_inputs]

report_power


# ============================================================
# 9. Export implementation reports
# ============================================================

report_route_status \
    -file [file join $output_dir route_status.rpt]

report_utilization \
    -file [file join $output_dir utilization_post_route.rpt]

report_timing_summary \
    -file [file join $output_dir timing_summary_post_route.rpt]

report_timing \
    -from [all_inputs] \
    -to [all_outputs] \
    -file [file join $output_dir timing_paths_post_route.rpt]

report_power \
    -file [file join $output_dir power_post_route.rpt]


# ============================================================
# 10. Save routed design checkpoint
# ============================================================

write_checkpoint -force \
    [file join $output_dir exp_post_route.dcp]


# ============================================================
# End of environment verification
# ============================================================

puts "Vivado environment verification completed."
puts "Generated outputs: $output_dir"
