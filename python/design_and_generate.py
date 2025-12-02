#!/usr/bin/env python3
"""
FIR Filter Design and Test Vector Generation
Designs a low-pass FIR filter, quantizes coefficients and test vectors to Q1.15,
and generates files for SystemVerilog testbench.
"""

import numpy as np
from scipy import signal
import os

# ============================================================================
# Configuration
# ============================================================================

N_TAPS = 16              # Number of filter taps
SAMPLE_RATE = 1000.0     # Sample rate in Hz
CUTOFF_FREQ = 100.0      # Low-pass cutoff frequency in Hz
N_SAMPLES = 100          # Number of test input samples
DATA_WIDTH = 16          # Data width for Q1.15 format

# Q1.15 format: 1 sign bit, 15 fractional bits
# Range: -1.0 to ~0.999969 (approximately 1.0 - 2^-15)
# Scaling factor: 2^15 = 32768

SCALE_FACTOR = 2**(DATA_WIDTH - 1)  # 32768 for Q1.15

# ============================================================================
# Filter Design
# ============================================================================

print("Designing FIR filter...")
print(f"  Taps: {N_TAPS}")
print(f"  Sample rate: {SAMPLE_RATE} Hz")
print(f"  Cutoff frequency: {CUTOFF_FREQ} Hz")

# Design low-pass FIR filter using windowed sinc method
# firwin returns normalized coefficients in range [-1, 1]
coeffs_float = signal.firwin(N_TAPS, CUTOFF_FREQ, fs=SAMPLE_RATE)

print(f"  Filter order: {len(coeffs_float)}")
print(f"  Coefficient range: [{coeffs_float.min():.6f}, {coeffs_float.max():.6f}]")

# ============================================================================
# Coefficient Quantization to Q1.15
# ============================================================================

# Quantize coefficients to Q1.15 format
# Multiply by 2^15, round to nearest integer, then clip to int16 range
# Clip BEFORE conversion to prevent overflow during astype
coeffs_q15_float = np.round(coeffs_float * SCALE_FACTOR)
coeffs_q15_float = np.clip(coeffs_q15_float, -32768, 32767)
coeffs_q15 = coeffs_q15_float.astype(np.int16)
# Final saturation check (redundant but safe)
coeffs_q15 = np.clip(coeffs_q15, -32768, 32767)

print("\nQuantized coefficients (Q1.15):")
for i, (cf, cq) in enumerate(zip(coeffs_float, coeffs_q15)):
    # Convert to unsigned 16-bit for hex display (convert to Python int first to avoid overflow)
    cq_unsigned = int(cq) & 0xFFFF
    print(f"  coeff[{i:2d}] = {cf:8.6f} -> {cq:6d} (0x{cq_unsigned:04x})")

# Write coefficients to memory file (hex format, one per line)
coeff_file = "coeffs.mem"
with open(coeff_file, 'w') as f:
    for coeff in coeffs_q15:
        # Write as 4-digit hex (handles negative numbers correctly in 2's complement)
        # Convert to Python int first to avoid overflow
        coeff_unsigned = int(coeff) & 0xFFFF
        f.write(f"{coeff_unsigned:04x}\n")

print(f"\nCoefficients written to {coeff_file}")

# ============================================================================
# Test Input Signal Generation
# ============================================================================

print("\nGenerating test input signal...")

# Create a test signal: impulse + two sinusoids
# Component 1: Impulse at the beginning
# Component 2: Low-frequency sine (should pass through filter)
# Component 3: High-frequency sine (should be attenuated)

t = np.arange(N_SAMPLES) / SAMPLE_RATE

# Low-frequency component (50 Hz - should pass)
freq_low = 50.0
signal_low = 0.5 * np.sin(2 * np.pi * freq_low * t)

# High-frequency component (200 Hz - should be attenuated)
freq_high = 200.0
signal_high = 0.3 * np.sin(2 * np.pi * freq_high * t)

# Impulse at sample 0
impulse = np.zeros(N_SAMPLES)
impulse[0] = 1.0

# Combined input signal
input_signal_float = signal_low + signal_high + 0.2 * impulse

print(f"  Input signal components:")
print(f"    - Impulse at t=0")
print(f"    - {freq_low} Hz sine (amplitude 0.5)")
print(f"    - {freq_high} Hz sine (amplitude 0.3)")

# Quantize input to Q1.15
# Clip to [-1.0, 1.0) range first to avoid overflow
input_signal_float = np.clip(input_signal_float, -1.0, 0.999969)
# Clip BEFORE conversion to prevent overflow during astype
input_q15_float = np.round(input_signal_float * SCALE_FACTOR)
input_q15_float = np.clip(input_q15_float, -32768, 32767)
input_q15 = input_q15_float.astype(np.int16)
# Final saturation check (redundant but safe)
input_q15 = np.clip(input_q15, -32768, 32767)

# Write input samples to file (hex format, one per line)
input_file = "x_input.txt"
with open(input_file, 'w') as f:
    for sample in input_q15:
        # Convert to Python int first to avoid overflow
        sample_unsigned = int(sample) & 0xFFFF
        f.write(f"{sample_unsigned:04x}\n")

print(f"  Input samples written to {input_file}")

# ============================================================================
# Golden Model Output Generation
# ============================================================================

print("\nComputing golden model output...")

# Compute output using floating-point filter
output_float = signal.lfilter(coeffs_float, [1.0], input_signal_float)

# For comparison with SystemVerilog, we need to match the quantization
# The SystemVerilog does:
#   1. Multiply Q1.15 inputs by Q1.15 coeffs -> Q2.30 result
#   2. Accumulate in 32-bit
#   3. Round and extract Q1.15 output
#
# To match this, we simulate the same quantization:
#   1. Multiply quantized inputs by quantized coeffs
#   2. Accumulate (this gives us Q2.30 in integer form)
#   3. Round and convert back to Q1.15

# Manual convolution with quantized values to match RTL behavior
output_q15_manual = np.zeros(N_SAMPLES, dtype=np.int32)

# Constants for overflow checking
INT32_MAX = 2147483647
INT32_MIN = -2147483648
INT16_MAX = 32767
INT16_MIN = -32768
Q2_30_MAX = INT32_MAX  # Maximum value in Q2.30 format
Q2_30_MIN = INT32_MIN  # Minimum value in Q2.30 format

for n in range(N_SAMPLES):
    # MAC operation: sum of input[i] * coeff[i] for i = 0 to N_TAPS-1
    # Use Python int for accumulation to avoid overflow during intermediate calculations
    acc = 0
    for i in range(min(N_TAPS, n + 1)):
        if n - i >= 0:
            # Q1.15 * Q1.15 = Q2.30 (31 bits, but we use 32-bit int)
            # Convert to Python int to avoid numpy overflow during multiplication
            input_val = int(input_q15[n - i])
            coeff_val = int(coeffs_q15[i])
            product = input_val * coeff_val
            
            # Check for overflow in product (should fit in int32 for Q1.15 * Q1.15)
            # Max: 32767 * 32767 = 1,073,676,289 (fits in int32)
            # Min: -32768 * 32767 = -1,073,725,376 (fits in int32)
            # So product is safe, but check accumulation
            
            # Accumulate with overflow check
            acc += product
            
            # Saturate accumulation to int32 range to prevent overflow
            if acc > INT32_MAX:
                acc = INT32_MAX
            elif acc < INT32_MIN:
                acc = INT32_MIN
    
    # Round: add 0.5 LSB (bit 14 = 2^14 = 16384)
    # Check for overflow before adding (rounding is positive, so no underflow risk)
    rounding_value = 1 << 14  # 16384
    if acc > INT32_MAX - rounding_value:
        # Would overflow, saturate to max
        acc_rounded = INT32_MAX
    else:
        # Safe to add rounding value (even if acc is negative, adding positive can't underflow)
        acc_rounded = acc + rounding_value
    
    # Extract Q1.15: bits [30:15] from Q2.30
    # In Python: shift right by 15, then mask to 16 bits
    # Use Python int for bit operations to avoid overflow
    val_16bit = (acc_rounded >> 15) & 0xFFFF
    
    # Convert unsigned 16-bit to signed 16-bit (two's complement)
    # Values >= 32768 represent negative numbers
    if val_16bit >= 32768:
        val_signed = val_16bit - 65536
    else:
        val_signed = val_16bit
    
    # Saturate to int16 range before conversion
    if val_signed > INT16_MAX:
        val_signed = INT16_MAX
    elif val_signed < INT16_MIN:
        val_signed = INT16_MIN
    
    # Convert to int16, then to int32 (automatically sign-extends)
    val_int16 = np.int16(val_signed)
    output_q15_manual[n] = np.int32(val_int16)

# Convert to int16 for final output with saturation
# Ensure all values are within int16 range (final safety check)
output_q15 = np.clip(output_q15_manual, INT16_MIN, INT16_MAX).astype(np.int16)

print(f"  Output range: [{output_q15.min()}, {output_q15.max()}]")

# Write expected outputs to file (hex format, one per line)
output_file = "y_expected.txt"
with open(output_file, 'w') as f:
    for sample in output_q15:
        # Convert to Python int first to avoid overflow
        sample_unsigned = int(sample) & 0xFFFF
        f.write(f"{sample_unsigned:04x}\n")

print(f"  Expected outputs written to {output_file}")

# ============================================================================
# Summary
# ============================================================================

print("\n" + "="*60)
print("Generation complete!")
print("="*60)
print(f"Generated files:")
print(f"  - {coeff_file} (coefficients)")
print(f"  - {input_file} (input samples)")
print(f"  - {output_file} (expected outputs)")
print("\nNext steps:")
print("  1. Ensure these files are in the simulation directory")
print("  2. Compile and run the SystemVerilog testbench")
print("  3. Check for 'ALL TESTS PASS' message")
print("="*60)

