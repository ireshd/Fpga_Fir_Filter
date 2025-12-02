// Testbench for FIR Filter
// Reads input samples and expected outputs from files
// Compares DUT outputs against golden model

`timescale 1ns / 1ps

module tb_fir_filter;

    // Parameters matching the DUT
    parameter int N_TAPS = 16;
    parameter int DATA_W = 16;
    parameter int COEFF_W = 16;
    parameter int SUM_W = 32;
    
    // Test parameters
    parameter int MAX_SAMPLES = 1000;
    parameter int TOLERANCE = 1;  // Allow 1 LSB difference for rounding
    
    // Clock and reset
    logic clk;
    logic rst_n;
    
    // DUT signals
    logic signed [DATA_W-1:0] x_in;
    logic x_valid;
    logic signed [DATA_W-1:0] y_out;
    logic y_valid;
    
    // Test vectors
    logic signed [DATA_W-1:0] x_inputs [0:MAX_SAMPLES-1];
    logic signed [DATA_W-1:0] y_expected [0:MAX_SAMPLES-1];
    
    // Test control
    int sample_count;
    int input_idx;
    int output_idx;
    int mismatch_count;
    int total_outputs;
    int diff;  // Difference for comparison
    
    // Clock generation: 10ns period (100 MHz)
    initial begin
        clk = 0;
        forever #5 clk = ~clk;
    end
    
    // Instantiate DUT
    fir_filter #(
        .N_TAPS(N_TAPS),
        .DATA_W(DATA_W),
        .COEFF_W(COEFF_W),
        .SUM_W(SUM_W)
    ) dut (
        .clk(clk),
        .rst_n(rst_n),
        .x_in(x_in),
        .x_valid(x_valid),
        .y_out(y_out),
        .y_valid(y_valid)
    );
    
    // Read test vectors from files
    initial begin
        // Read input samples
        $readmemh("x_input.txt", x_inputs);
        
        // Read expected outputs
        $readmemh("y_expected.txt", y_expected);
        
        $display("========================================");
        $display("FIR Filter Testbench");
        $display("========================================");
        $display("Loaded test vectors from files");
    end
    
    // Reset generation
    initial begin
        rst_n = 0;
        x_in = 0;
        x_valid = 0;
        input_idx = 0;
        output_idx = 0;
        mismatch_count = 0;
        total_outputs = 0;
        
        // Hold reset for 10 clock cycles
        repeat(10) @(posedge clk);
        rst_n = 1;
        @(posedge clk);
        
        $display("Reset released, starting test...");
        
        // Drive input samples
        for (input_idx = 0; input_idx < MAX_SAMPLES; input_idx++) begin
            @(posedge clk);
            x_in = x_inputs[input_idx];
            x_valid = 1'b1;
        end
        
        // Stop driving inputs
        @(posedge clk);
        x_valid = 1'b0;
        
        // Wait for remaining outputs to be produced
        // Filter has pipeline delay, wait extra cycles
        repeat(N_TAPS + 10) @(posedge clk);
        
        // Print results
        $display("========================================");
        $display("Test Results");
        $display("========================================");
        $display("Total outputs captured: %0d", total_outputs);
        $display("Mismatches: %0d", mismatch_count);
        
        if (mismatch_count == 0) begin
            $display("========================================");
            $display("ALL TESTS PASS");
            $display("========================================");
        end else begin
            $display("========================================");
            $display("TEST FAILED");
            $display("========================================");
        end
        
        $finish;
    end
    
    // Monitor outputs and compare with expected values
    always @(posedge clk) begin
        if (rst_n && y_valid) begin
            total_outputs = total_outputs + 1;
            
            // Calculate absolute difference
            if (y_out > y_expected[output_idx]) begin
                diff = y_out - y_expected[output_idx];
            end else begin
                diff = y_expected[output_idx] - y_out;
            end
            
            // Check if difference is within tolerance
            if (diff > TOLERANCE) begin
                mismatch_count = mismatch_count + 1;
                $display("Mismatch at output %0d: expected = %0d (0x%04h), got = %0d (0x%04h), diff = %0d",
                    output_idx, y_expected[output_idx], y_expected[output_idx],
                    y_out, y_out, diff);
            end
            
            output_idx = output_idx + 1;
            
            // Safety check to avoid array bounds issues
            if (output_idx >= MAX_SAMPLES) begin
                $display("Warning: Reached maximum sample count");
            end
        end
    end

endmodule

