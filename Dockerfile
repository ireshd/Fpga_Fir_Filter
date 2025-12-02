# Start from a Python image so we get Python + pip easily
FROM python:3.12-slim

# Install system dependencies
# - build-essential: compilers, etc.
# - iverilog: open-source Verilog/SystemVerilog simulator
# - gtkwave: waveform viewer (optional but nice)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        build-essential \
        iverilog \
        gtkwave \
    && rm -rf /var/lib/apt/lists/*

# Install Python packages for DSP modeling
RUN pip install --no-cache-dir numpy scipy

# Set the working directory inside the container
WORKDIR /workspace

# By default, we won’t copy the project so you can mount it from the host.
# But you could uncomment this if you prefer copying:
# COPY . /workspace

# Default command: just drop into a shell
CMD ["/bin/bash"]
