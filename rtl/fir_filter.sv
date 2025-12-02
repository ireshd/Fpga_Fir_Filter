// FIR Filter Module
// Parameterizable fixed-point FIR filter with Q1.15 format
// Inputs and coefficients: signed 16-bit Q1.15
// Internal accumulation: wider width (32-bit)
// Output: signed 16-bit Q1.15

module fir_filter #(
    parameter int N_TAPS = 16,      // Number of filter taps
    parameter int DATA_W = 16,      // Input/output data width (Q1.15)
    parameter int COEFF_W = 16,     // Coefficient width (Q1.15)
    parameter int SUM_W = 32        // Internal accumulator width
)(
    input  logic                clk,
    input  logic                rst_n,
    input  logic signed [DATA_W-1:0]  x_in,      // Input sample (Q1.15)
    input  logic                x_valid,         // Input valid signal
    output logic signed [DATA_W-1:0]  y_out,     // Output sample (Q1.15)
    output logic                y_valid          // Output valid signal
);

    // Shift register to store past N_TAPS samples
    logic signed [DATA_W-1:0] shift_reg [0:N_TAPS-1];
    
    // Coefficient ROM - initialized from coeffs.mem file
    logic signed [COEFF_W-1:0] coeffs [0:N_TAPS-1];
    
    // Internal accumulator for multiply-and-accumulate
    logic signed [SUM_W-1:0] mac_sum;
    
    // Pipeline register for valid signal
    logic valid_pipe [0:1];
    
    // Initialize coefficients from memory file
    initial begin
        $readmemh("coeffs.mem", coeffs);
    end
    
    // Shift register: shift in new sample when valid
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            for (int i = 0; i < N_TAPS; i++) begin
                shift_reg[i] <= '0;
            end
        end else if (x_valid) begin
            // Shift all samples right, insert new sample at index 0
            for (int i = N_TAPS-1; i > 0; i--) begin
                shift_reg[i] <= shift_reg[i-1];
            end
            shift_reg[0] <= x_in;
        end
    end
    
    // Valid signal pipeline (2 cycles: one for MAC, one for rounding)
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            valid_pipe[0] <= 1'b0;
            valid_pipe[1] <= 1'b0;
        end else begin
            valid_pipe[0] <= x_valid;
            valid_pipe[1] <= valid_pipe[0];
        end
    end
    
    // Multiply-and-accumulate: parallel MAC operation
    // Q1.15 * Q1.15 = Q2.30 (30 fractional bits)
    // We accumulate in SUM_W bits (32-bit) to avoid overflow
    always_comb begin
        mac_sum = '0;
        for (int i = 0; i < N_TAPS; i++) begin
            // Multiply: shift_reg[i] * coeffs[i]
            // Result is (DATA_W + COEFF_W - 1) bits = 31 bits
            // Sign-extend to SUM_W (32 bits) for accumulation
            mac_sum = mac_sum + (shift_reg[i] * coeffs[i]);
        end
    end
    
    // Output rounding and truncation
    // mac_sum is Q2.30 format (32-bit signed)
    // Q1.15 * Q1.15 = Q2.30: product has 2 sign bits + 30 fractional bits
    // In 32-bit signed: bits [31:0] where [30:0] is the product value
    // To convert Q2.30 -> Q1.15: extract bits [30:15] and round using bit 14
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            y_out <= '0;
        end else if (valid_pipe[1]) begin
            // Add rounding: 0.5 LSB of Q1.15 output = bit 14 of Q2.30 input
            logic signed [SUM_W-1:0] rounded;
            rounded = mac_sum + (1 << 14);  // Add 0.5 LSB for rounding to nearest
            // Extract Q1.15: bits [30:15] from Q2.30 (matches Python: acc >> 15)
            // This gives us 16 bits: 1 sign bit (bit 30) + 15 fractional bits (bits [29:15])
            y_out <= rounded[30:15];        // Extract Q1.15 result
        end else begin
            y_out <= '0;
        end
    end
    
    // Output valid is delayed by 2 cycles from input valid
    assign y_valid = valid_pipe[1];

endmodule

