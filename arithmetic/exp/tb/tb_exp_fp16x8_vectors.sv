// ============================================================================
// File: tb_exp_fp16x8_vectors.sv
//
// Purpose:
//   Comprehensive numerical verification of the eight-lane FP16 EXP unit.
//
// Verification methodology:
//   1. Read Python-generated inputs and expected outputs from vectors.txt.
//   2. Apply eight FP16 inputs simultaneously.
//   3. Allow the combinational DUT to settle.
//   4. Compare each output against its expected result.
//   5. Write actual results to actual.txt for Python numerical analysis.
//   6. Report the overall strict verification result.
//
// Unlike the directed smoke tests, this testbench requires exact agreement
// with the reference, except for the permitted quiet NaN representations.
// ============================================================================

`timescale 1ns/1ps

module tb_exp_fp16x8_vectors;

    // ========================================================================
    // Signal declarations
    // ========================================================================

    // Eight parallel lanes, each containing a 16-bit FP16 operand.
    logic [7:0][15:0] X = '0;
    wire  [7:0][15:0] R;

    // Expected FP16 results for the current input vector.
    logic [7:0][15:0] expected;


    // ========================================================================
    // Device Under Test
    // ========================================================================

    // SystemVerilog wrapper containing eight FloPoCo VHDL EXP cores.

    exp_fp16x8 DUT (
        .X(X),
        .R(R)
    );


    // ========================================================================
    // Numerical comparison function
    // ========================================================================

    // A function is used because the comparison requires no simulation
    // delays and returns a single Boolean result.
    //
    // automatic gives each invocation its own local variable storage.
    //
    // Return value:
    //   1 - Actual output satisfies the strict comparison criterion.
    //   0 - Verification mismatch.

    function automatic bit fp16_matches(
        input logic [15:0] actual,
        input logic [15:0] reference
    );

        // Reject outputs containing unknown or high-impedance bits.
        if ($isunknown(actual))
            return 1'b0;


        // If the expected output is a quiet NaN, accept any quiet NaN,
        // regardless of its sign or remaining payload bits.
        //
        // FP16 quiet NaN:
        //   Exponent [14:10] = 11111
        //   Fraction MSB [9] = 1

        if (reference == 16'h7E00)
            return (actual[14:9] == 6'b111111);


        // Positive infinity must match its exact FP16 encoding.

        if (reference == 16'h7C00)
            return (actual == 16'h7C00);


        // If the reference is finite, reject infinity and NaN outputs.
        // Both have an exponent field containing all ones.

        if (actual[14:10] == 5'b11111)
            return 1'b0;


        // Strict comparison for ordinary finite results.
        // Unlike the smoke tests, no ULP tolerance is permitted.

        return (actual == reference);

    endfunction


    // ========================================================================
    // Main verification process
    // ========================================================================

    initial begin

        // File descriptors returned by $fopen.
        // These integers identify the files during simulation.

        int vectors_file;
        int actual_file;

        // Number of values successfully read by $fscanf.

        int scan_status;

        // Static verification counters, initialized once and
        // retained throughout the simulation.
        //
        // vector_count counts complete sets of eight inputs.
        // failures counts individual mismatching output lanes.

        static int vector_count = 0;
        static int failures     = 0;

        // Holds one complete line from the input file.

        string vector_line;

        // Temporary storage for a complete input vector.
        logic [7:0][15:0] stimulus;


        // --------------------------------------------------------------------
        // Step 1: Open the verification files
        // --------------------------------------------------------------------

        // "r" opens an existing file for reading.
        // "w" creates or overwrites a file for writing.
        //
        // These files are located relative to the simulator's
        // working directory.

        vectors_file = $fopen("vectors.txt", "r");

        if (vectors_file == 0)
            $fatal(1, "Unable to open vectors.txt");


        actual_file = $fopen("actual.txt", "w");

        if (actual_file == 0) begin
            $fclose(vectors_file);
            $fatal(1, "Unable to open actual.txt");
        end


        // --------------------------------------------------------------------
        // Step 2: Process all input vectors
        // --------------------------------------------------------------------

        // $fgets reads one complete line from vectors.txt.
        // The loop continues until no more lines can be read.
        //
        // Each line contains eight input/reference pairs:
        //
        // X0 E0 X1 E1 X2 E2 ... X7 E7
        //
        // where X is an input encoding and E is its expected output.

        while ($fgets(vector_line, vectors_file) != 0) begin


            // ---------------------------------------------------------------
            // Step 2.1: Parse the hexadecimal test vector
            // ---------------------------------------------------------------

            // $sscanf extracts formatted values from a string.
            // %h specifies a hexadecimal value.
            //
            // Reading all 16 fields together preserves the vector's
            // row structure and allows malformed rows to be detected.

            scan_status = $sscanf(
                vector_line,
                "%h %h %h %h %h %h %h %h %h %h %h %h %h %h %h %h",

                stimulus[0], expected[0],
                stimulus[1], expected[1],
                stimulus[2], expected[2],
                stimulus[3], expected[3],
                stimulus[4], expected[4],
                stimulus[5], expected[5],
                stimulus[6], expected[6],
                stimulus[7], expected[7]
            );


            // Every complete vector must contain exactly eight
            // input/reference pairs.

            if (scan_status != 16)
                $fatal(
                    1,
                    "Malformed test vector at row %0d",
                    vector_count + 1
                );


            // ---------------------------------------------------------------
            // Step 2.2: Apply all eight inputs simultaneously
            // ---------------------------------------------------------------

            // Both X and stimulus are 128-bit multidimensional packed
            // arrays, so the entire vector can be assigned directly.

            X = stimulus;


            // ---------------------------------------------------------------
            // Step 2.3: Wait for the DUT to settle
            // ---------------------------------------------------------------

            // Suspend the process for 20 ns of simulation time, allowing
            // signal changes to propagate throughout the combinational DUT.
            //
            // This is a simulation settling interval, not the actual
            // hardware propagation delay.

            #20;

            vector_count++;


            // ---------------------------------------------------------------
            // Step 2.4: Verify each output lane
            // ---------------------------------------------------------------

            for (int i = 0; i < 8; i++) begin

                // Export the actual FP16 encoding to actual.txt.
                //
                // %04h prints a 16-bit value as four hexadecimal digits.
                // Results are written in lane order from 0 to 7,
                // matching the format required by analyze.py.

                $fwrite(actual_file, " %04h", R[i]);


                // Compare the actual result against its reference.
                // Continue testing after a mismatch so that the complete
                // numerical error distribution can be characterized.

                if (!fp16_matches(R[i], expected[i])) begin

                    failures++;


                    // Print only the first eight mismatches to avoid
                    // overwhelming the simulation console.
                    //
                    // All actual results are still exported for analysis.

                    if (failures <= 8)
                        $warning(
                            "Vector %0d | Lane %0d | X=%04h | Expected=%04h | Actual=%04h",
                            vector_count, i, X[i], expected[i], R[i]
                        );

                end

            end


            // Finish the current output row.
            // Each line of actual.txt contains eight lane results.

            $fwrite(actual_file, "\n");

        end


        // --------------------------------------------------------------------
        // Step 3: Close the verification files
        // --------------------------------------------------------------------

        // Close both files before reporting the final result.
        // This ensures the exported data is available to analyze.py.

        $fclose(vectors_file);
        $fclose(actual_file);


        // --------------------------------------------------------------------
        // Step 4: Report the verification summary
        // --------------------------------------------------------------------

        $display("========================================");
        $display("EXPx8 numerical verification summary");
        $display("========================================");
        $display("Test vectors:      %0d", vector_count);
        $display("Lane comparisons:  %0d", vector_count * 8);
        $display("Strict matches:    %0d", vector_count * 8 - failures);
        $display("Strict mismatches: %0d", failures);
        $display("========================================");


        // Preserve the original VHDL testbench's minimum vector count
        // and strict zero-mismatch acceptance criterion.
        //
        // The current FloPoCo EXP implementation is expected to produce
        // strict rounding mismatches. Therefore, a strict failure does
        // not necessarily indicate a problem with the HDL migration.

        if (vector_count < 2048)
            $fatal(1, "Insufficient verification vectors");

        if (failures != 0)
            $fatal(1, "EXPx8 strict verification failed");

        $display("All EXPx8 verification tests passed!");

        $finish;

    end

endmodule