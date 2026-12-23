// ============================================================================
// File: tb_exp_fp16.sv
//
// Purpose:
//   Functional verification of a single FP16 exponential unit generated
//   by FloPoCo.
//
// DUT:
//   IEEEFPExp_5_10_comb_uid2 (VHDL)
//
// Verification methodology:
//   1. Apply an FP16 input to the DUT.
//   2. Allow the combinational logic to settle.
//   3. Sample the output.
//   4. Compare the output against a predefined FP16 reference.
//   5. Report PASS or FAIL.
//
// This testbench performs directed smoke tests, not exhaustive verification.
// ============================================================================


// Simulation time configuration:
//   1ns - simulation time unit. A delay of #20 represents 20 ns.
//   1ps - simulation time precision. The simulator can represent time
//         increments as small as 1 ps.
//
// These parameters affect simulation only, not synthesized hardware.

`timescale 1ns/1ps


module tb_exp_fp16;

    // ========================================================================
    // Signal declarations
    // ========================================================================

    // logic: a four-state SystemVerilog variable type (0, 1, X, Z).
    // Used here because X is assigned procedurally inside the testbench task.
    logic [15:0] X;

    // wire: a net driven by a hardware connection.
    // Used here because R is driven by the output port of the DUT.
    wire [15:0] R;


    // ========================================================================
    // Device Under Test (DUT)
    // ========================================================================

    // Instantiate a single FloPoCo-generated VHDL exponential core.
    //
    // X: 16-bit IEEE FP16 input representing x.
    // R: 16-bit IEEE FP16 output approximating exp(x).
    //
    // The core is entirely combinational:
    // No clock, reset, enable or handshake signals are required.
    //
    // Connecting a SystemVerilog testbench to a VHDL entity requires
    // a mixed-language simulator, such as XSim or Xcelium.

    IEEEFPExp_5_10_comb_uid2 DUT (
        .X(X),
        .R(R)
    );


    // ========================================================================
    // Reusable verification task
    // ========================================================================

    // A task is a reusable procedural block that can accept arguments,
    // perform calculations and contain simulation timing controls.
    //
    // Unlike a SystemVerilog function, a task can contain delay statements
    // such as #20, which suspend execution until a later simulation time.
    //
    // We use a task because each test requires applying an input, waiting
    // for the DUT output to settle, and then checking the result.
    //
    // The automatic keyword gives each invocation its own local variable
    // storage, preventing different invocations from sharing local variables.

    task automatic check_exp(

        // Raw IEEE FP16 encoding of the input operand.
        input logic [15:0] input_bits,

        // Precomputed IEEE FP16 reference output.
        input logic [15:0] expected_bits,

        // Descriptive name used in simulation messages.
        input string test_name
    );

        // Use 32-bit signed integers for verification arithmetic.
        //
        // Although the FP16 encodings are only 16 bits wide,
        // subtracting two unsigned 16-bit values can produce
        // a result between -65535 and +65535.
        //
        // Therefore, at least 17 signed bits are required
        // to prevent arithmetic overflow.
        //
        // Using the standard 32-bit int type simplifies the
        // calculations without affecting synthesized hardware,
        // since these variables belong to the testbench.
        //
        // These variables store integer encodings, NOT decoded
        // floating-point numerical values.

        int actual;
        int expected;
        int error;


        // --------------------------------------------------------------------
        // Step 1: Apply the input
        // --------------------------------------------------------------------

        // Drive the FP16 input encoding into the DUT.
        //
        // The blocking assignment (=) updates X immediately within
        // the current procedural execution.

        X = input_bits;


        // --------------------------------------------------------------------
        // Step 2: Wait for the combinational output to settle
        // --------------------------------------------------------------------

        // Suspend the task for 20 ns of simulation time, allowing
        // signal changes to propagate throughout the combinational DUT.
        //
        // This is a simulation settling interval, not the actual
        // hardware propagation delay, which will be determined
        // through synthesis, implementation and timing analysis.

        #20;


        // --------------------------------------------------------------------
        // Step 3: Convert bit patterns to integer encodings
        // --------------------------------------------------------------------

        // The int'(...) syntax performs an explicit SystemVerilog type cast.
        //
        // Since R and expected_bits are unsigned 16-bit vectors,
        // their encoded values are extended into 32-bit integers.
        //
        // Example:
        //   FP16 encoding:   16'h3C00
        //   FP16 value:      1.0
        //   Integer encoding: 15360
        //
        // Casting does NOT decode the FP16 number into its real value.

        actual   = int'(R);
        expected = int'(expected_bits);


        // --------------------------------------------------------------------
        // Step 4: Calculate the absolute encoding difference
        // --------------------------------------------------------------------

        // Calculate the signed difference between the actual and
        // expected FP16 encodings.

        error = actual - expected;

        // Convert the signed difference into an absolute difference.
        //
        // Example:
        //   Actual:   16'h3CDE
        //   Expected: 16'h3CDD
        //   Error:    1 representable FP16 step

        if (error < 0)
            error = -error;


        // --------------------------------------------------------------------
        // Step 5: Verify the output
        // --------------------------------------------------------------------

        // Immediate assertion:
        // Evaluates the specified condition when execution reaches it.
        //
        // $isunknown(R):
        // Returns true if any bit in R contains an unknown (X) or
        // high-impedance (Z) value.
        //
        // !$isunknown(R):
        // Ensures that every output bit is a known binary value.
        //
        // error <= 2:
        // Preserves the original directed testbench tolerance of
        // two representable FP16 encoding steps.
        //
        // IMPORTANT:
        // Integer encoding distance corresponds to representable steps
        // for these nonnegative, finite FP16 results.
        // This method must not be blindly reused for general signed
        // floating-point arithmetic.
        //
        // This tolerance is intended for smoke testing only.
        // It does not establish correctly rounded or faithfully
        // rounded arithmetic.

        assert (!$isunknown(R) && error <= 2)

        else begin

            // $fatal reports a verification failure and terminates
            // the simulation.
            //
            // Formatting:
            //   %s - string
            //   %h - hexadecimal representation

            $fatal(1,
                "FAIL: EXP scalar | Test=%s | Input=%04h | Expected=%04h | Actual=%04h | Error=%0d",
                test_name,
                input_bits,
                expected_bits,
                R,
                error
            );

        end


        // --------------------------------------------------------------------
        // Step 6: Report successful verification
        // --------------------------------------------------------------------

        // Execution reaches this statement if the assertion passes.
        // $display prints a message to the simulator console.

        //$display("PASS: %s", test_name);

        // Display the complete successful directed test result.
        //
        // Input, expected and actual values are raw FP16 encodings.
        // Error represents the absolute encoding distance.

        $display(
            "PASS: EXP scalar | Test=%s | Input=%04h | Expected=%04h | Actual=%04h | Error=%0d",
            test_name,
            input_bits,
            expected_bits,
            R,
            error
        );

    endtask


    // ========================================================================
    // Main test sequence
    // ========================================================================

    // An initial block begins execution once, at simulation time zero.
    //
    // The task calls below execute sequentially.
    // Each task call consumes 20 ns of simulation time before returning.
    //
    // All seven test cases use the SAME exponential core.
    // They do not represent seven parallel hardware instances.

    initial begin

        // Zero input: exp(0) = 1
        check_exp(16'h0000, 16'h3C00, "exp(0)");

        // Positive input: exp(1) approximately 2.71828
        check_exp(16'h3C00, 16'h4170, "exp(1)");

        // Negative input: exp(-1) approximately 0.36788
        check_exp(16'hBC00, 16'h35E3, "exp(-1)");

        // Larger positive input: exp(2) approximately 7.38906
        check_exp(16'h4000, 16'h4764, "exp(2)");

        // Larger negative input: exp(-2) approximately 0.13534
        check_exp(16'hC000, 16'h3055, "exp(-2)");

        // Positive fractional input: exp(0.5) approximately 1.64872
        check_exp(16'h3800, 16'h3E98, "exp(0.5)");

        // Negative fractional input: exp(-0.5) approximately 0.60653
        check_exp(16'hB800, 16'h38DA, "exp(-0.5)");


        // All seven directed tests have completed successfully.

        $display("All extended EXP tests completed!");


        // Terminate the simulation normally.
        //
        // Total simulation time:
        // 7 test cases * 20 ns = 140 ns.

        $finish;

    end

endmodule