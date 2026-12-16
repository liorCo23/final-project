`timescale 1ns/1ps

// Parameterized parallel FP16 exponential (EXP) module.
// Each lane independently computes R[i] = exp(X[i])
// using a dedicated FloPoCo combinational VHDL core.

module exp_fp16x8 #(
    parameter int LANES = 8  // Number of parallel EXP instances
)(
    // Packed multidimensional arrays.
    // Each lane contains a 16-bit IEEE 754 half-precision value.
    input  wire [LANES-1:0][15:0] X,
    output wire [LANES-1:0][15:0] R
);

    // Generate LANES independent EXP hardware instances.
    // The loop is evaluated during elaboration, creating
    // dedicated hardware for each lane rather than sequential execution.
    for (genvar i = 0; i < LANES; i++) begin : gen_exp

        // Instantiate the original FloPoCo FP16 EXP VHDL core.
        // Each instance connects exclusively to its corresponding
        // input and output lane, allowing parallel computation.
        IEEEFPExp_5_10_comb_uid2 exp_core (
            .X(X[i]),  // FP16 input operand
            .R(R[i])   // FP16 exponential result
        );

    end

endmodule
