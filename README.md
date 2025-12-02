# FPGA FIR Filter Project

A complete implementation of a fixed-point FIR (Finite Impulse Response) filter in SystemVerilog with Python-based golden model verification. This project demonstrates DSP filter design, fixed-point arithmetic, and hardware-software co-verification techniques commonly used in FPGA and ASIC development.

## Overview

This project implements a parameterizable FIR filter that:
- Accepts 16-bit signed input samples in Q1.15 fixed-point format
- Uses 16-bit signed coefficients in Q1.15 format
- Performs parallel multiply-and-accumulate operations
- Produces 16-bit signed output samples in Q1.15 format
- Is verified against a Python golden model using scipy.signal

## Fixed-Point Format: Q1.15

The Q1.15 format represents fixed-point numbers with:
- **1 sign bit** (most significant bit)
- **15 fractional bits** (bits 14:0)
- **No integer bits** (pure fractional representation)

### Format Details:
- **Range**: -1.0 to approximately 0.999969 (1.0 - 2^-15)
- **Scaling factor**: 2^15 = 32768
- **Example**: The integer value `16384` (0x4000) represents `0.5` in decimal
- **Example**: The integer value `-16384` (0xC000) represents `-0.5` in decimal

### Arithmetic:
- **Multiplication**: Q1.15 × Q1.15 = Q2.30 (30 fractional bits)
- **Accumulation**: Performed in 32-bit width to prevent overflow
- **Output conversion**: Q2.30 → Q1.15 via rounding and bit extraction

## Project Structure

```
fpga_fir_filter/
├── rtl/
│   └── fir_filter.sv          # FIR filter RTL module
├── tb/
│   └── tb_fir_filter.sv       # SystemVerilog testbench
├── python/
│   └── design_and_generate.py  # Filter design and test vector generation
├── matlab/
│   └── verify_fir_filter.m    # MATLAB verification script
├── sim/
│   └── run_notes.txt          # Simulation instructions
└── README.md                  # This file
```

## Prerequisites

- **Python 3** with numpy and scipy
- **Icarus Verilog** (iverilog) - Free, open-source Verilog simulator
  - Install on Ubuntu/Debian: `sudo apt-get install iverilog`
  - Install on macOS: `brew install icarus-verilog`
  - Install on Windows: Download from [iverilog.wikia.com](http://iverilog.wikia.com)
- **MATLAB** (optional) - For additional verification

## Quick Start

### 1. Generate Test Vectors

First, run the Python script to design the filter and generate test vectors:

```bash
python3 python/design_and_generate.py
```

This creates:
- `coeffs.mem` - Filter coefficients in hexadecimal
- `x_input.txt` - Input test samples in hexadecimal
- `y_expected.txt` - Expected output samples in hexadecimal

### 2. Run Simulation

Compile and simulate the SystemVerilog testbench using Icarus Verilog (iverilog) and vvp:

**Compile:**
```bash
iverilog -g2012 -o simv rtl/fir_filter.sv tb/tb_fir_filter.sv
```

**Run Simulation:**
```bash
vvp simv
```

Or compile and run in one step:
```bash
iverilog -g2012 -o simv rtl/fir_filter.sv tb/tb_fir_filter.sv && vvp simv
```

**Note:** The `-g2012` flag enables SystemVerilog support. Make sure the test vector files (`coeffs.mem`, `x_input.txt`, `y_expected.txt`) are in the current directory when running the simulation.

### 3. Verify Results

Look for the message `ALL TESTS PASS` in the simulation log. The testbench compares the RTL output against the Python golden model with 1 LSB tolerance for rounding differences.

## Module Parameters

The FIR filter module supports the following parameters:

- `N_TAPS` (default: 16) - Number of filter taps
- `DATA_W` (default: 16) - Input/output data width
- `COEFF_W` (default: 16) - Coefficient width
- `SUM_W` (default: 32) - Internal accumulator width

## Filter Design

The Python script designs a low-pass FIR filter using `scipy.signal.firwin` with:
- **16 taps** (configurable)
- **Sample rate**: 1000 Hz
- **Cutoff frequency**: 100 Hz

The test input signal consists of:
- An impulse at t=0
- A 50 Hz sine wave (should pass through the filter)
- A 200 Hz sine wave (should be attenuated)

## Implementation Details

### RTL Architecture

1. **Shift Register**: Stores the last N_TAPS input samples
2. **Coefficient ROM**: Loaded from `coeffs.mem` file
3. **Parallel MAC**: All taps computed in parallel using combinational logic
4. **Rounding**: Output is rounded to nearest Q1.15 value

### Pipeline Stages

- **Stage 0**: Input sample captured into shift register
- **Stage 1**: MAC computation (combinational)
- **Stage 2**: Rounding and output register
- Total latency: 2 clock cycles from input valid to output valid

## Verification Flow

```
Python Script                    SystemVerilog Testbench
     |                                    |
     |-- Design filter                    |
     |-- Quantize coefficients            |
     |-- Generate test inputs             |
     |-- Compute golden outputs           |
     |                                    |
     |-- Write coeffs.mem --------------->|-- Read coeffs.mem
     |-- Write x_input.txt -------------->|-- Read x_input.txt
     |-- Write y_expected.txt ----------->|-- Read y_expected.txt
     |                                    |
     |                                    |-- Drive DUT with inputs
     |                                    |-- Capture DUT outputs
     |                                    |-- Compare vs. expected
     |                                    |-- Print PASS/FAIL
```

## Skills Demonstrated

This project showcases:

- **DSP Filter Design**: Using scipy.signal for FIR filter design
- **Fixed-Point Arithmetic**: Understanding and implementing Q-format arithmetic
- **SystemVerilog RTL**: Clean, synthesizable hardware description
- **Hardware-Software Co-Verification**: Python golden model vs. RTL
- **Testbench Development**: Self-checking testbench with file I/O
- **FPGA-Ready Code**: Synthesizable RTL suitable for Xilinx/Intel FPGAs

## Extending the Project

Potential enhancements:

- Add support for different filter types (high-pass, band-pass, band-stop)
- Implement a serial MAC architecture for area optimization
- Add coefficient reload capability
- Support for different fixed-point formats
- Add Vivado/Quartus project files
- Implement a streaming interface with backpressure

## License

This project is provided as-is for educational and portfolio purposes.

