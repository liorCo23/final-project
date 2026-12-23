// ============================================================================
// File: tb_exp_fp16x8.sv
//
// Purpose:
//   Functional verification of eight parallel FP16 exponential cores.
//
// Verification methodology:
//   1. Apply eight independent FP16 inputs simultaneously.
//   2. Allow the combinational DUT to settle.
//   3. Compare each output lane against its expected result.
//   4. Report PASS or FAIL for every lane.
//
// This testbench performs directed parallel smoke tests.
// ============================================================================

`timescale 1ns/1ps

module tb_exp_fp16x8;

    // ========================================================================
    // Signal declarations
    // ========================================================================

    // Multidimensional packed arrays:
    // [7:0]  - eight independent EXP lanes.
    // [15:0] - 16-bit IEEE FP16 operand in each lane.
    //
    // X is assigned procedurally by the testbench.
    // R is driven by the DUT output ports.

    logic [7:0][15:0] X;
    wire  [7:0][15:0] R;


    // ========================================================================
    // Test vectors
    // ========================================================================

    // Constant unpacked arrays containing eight FP16 encodings.
    //
    // localparam prevents these values from being modified during simulation.
    // [0:7] defines the array indices in ascending order.
    // The assignment pattern '{...} initializes each array element.

    localparam logic [15:0] inputs [0:7] = '{
        16'h0000,   // Lane 0:  0
        16'h3C00,   // Lane 1:  1
        16'hBC00,   // Lane 2: -1
        16'h4000,   // Lane 3:  2
        16'hC000,   // Lane 4: -2
        16'h3800,   // Lane 5:  0.5
        16'hB800,   // Lane 6: -0.5
        16'h4200    // Lane 7:  3
    };


    // Precomputed FP16 reference results.
    // Each expected result corresponds to the input at the same index.

    localparam logic [15:0] expected [0:7] = '{
        16'h3C00,   // exp(0)
        16'h4170,   // exp(1)
        16'h35E3,   // exp(-1)
        16'h4764,   // exp(2)
        16'h3055,   // exp(-2)
        16'h3E98,   // exp(0.5)
        16'h38DA,   // exp(-0.5)
        16'h4D05    // exp(3)
    };


    // ========================================================================
    // Device Under Test (DUT)
    // ========================================================================

    // Instantiate the SystemVerilog EXPx8 wrapper, which contains
    // eight independent FloPoCo-generated VHDL exponential cores.
    //
    // All eight cores operate combinationally and in parallel.

    exp_fp16x8 DUT (
        .X(X),
        .R(R)
    );


    // ========================================================================
    // Main verification process
    // ========================================================================

    initial begin

        // Use 32-bit signed integers to prevent overflow during
        // subtraction of unsigned 16-bit encodings.
        //
        // These variables represent integer encodings, not decoded
        // floating-point numerical values.

        int actual_value;
        int expected_value;
        int error;

        // Static verification counter, initialized once and
        // retained throughout the simulation.
        static int failures = 0;

        // --------------------------------------------------------------------
        // Step 1: Apply all eight inputs
        // --------------------------------------------------------------------

        // Assign each predefined input to its corresponding lane.
        //
        // Although the loop executes procedurally, there are no delay
        // statements inside it. Therefore, all eight assignments occur
        // at the same simulation time.

        for (int i = 0; i < 8; i++) begin
            X[i] = inputs[i];
        end


        // --------------------------------------------------------------------
        // Step 2: Allow the DUT to settle
        // --------------------------------------------------------------------

        // Suspend the process for 20 ns of simulation time, allowing
        // signal changes to propagate throughout the combinational DUT.
        //
        // This is a simulation settling interval, not the actual
        // hardware propagation delay, which will be determined
        // through synthesis, implementation and timing analysis.

        #20;


        // --------------------------------------------------------------------
        // Step 3: Verify each output lane
        // --------------------------------------------------------------------

        for (int i = 0; i < 8; i++) begin

            // Cast the unsigned FP16 encodings into 32-bit integers.
            // The cast extends the bit patterns without decoding FP16.

            actual_value   = int'(R[i]);
            expected_value = int'(expected[i]);


            // Calculate the absolute difference between the encodings.

            error = actual_value - expected_value;

            if (error < 0)
                error = -error;


            // Verify that the output contains no unknown bits and that
            // the encoding difference does not exceed two FP16 steps.
            //
            // This preserves the original VHDL smoke-test tolerance.
            // Encoding distance is appropriate here because the expected
            // outputs are nonnegative and finite.

            assert (!$isunknown(R[i]) && error <= 2)

            begin

                // Display the complete successful parallel lane result.

                $display(
                    "PASS: EXP lane %0d | Input=%04h | Expected=%04h | Actual=%04h | Error=%0d",
                    i,
                    inputs[i],
                    expected[i],
                    R[i],
                    error
                );

            end

            else begin

                // Record the failure without immediately terminating
                // the simulation, allowing all eight lanes to be checked.

                failures++;

                $error(
                    "FAIL: EXP lane %0d | Input=%04h | Expected=%04h | Actual=%04h | Error=%0d",
                    i,
                    inputs[i],
                    expected[i],
                    R[i],
                    error
                );

            end

        end


        // --------------------------------------------------------------------
        // Step 4: Report the final verification result
        // --------------------------------------------------------------------

        // Terminate with a failure if any of the eight lanes failed.
        // Otherwise, report successful completion of all directed tests.

        if (failures != 0)
            $fatal(1, "%0d out of 8 EXP lanes failed", failures);

        $display("All 8 parallel EXP tests passed!");

        // Total simulation time: 20 ns.
        $finish;

    end

endmodule