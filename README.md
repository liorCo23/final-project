# Final Project - Neural Network Accelerator

## Project Overview

RTL implementation, reconstruction, simulation and
verification of neural network accelerator architectures.

## Current Module

FP16 Exponential Unit:
- IEEE 754 binary16 input and output
- Exponential core generated using FloPoCo
- Eight parallel exponential processing lanes
- Functional verification using GHDL

## Development Tools

- VS Code
- WSL2 / Ubuntu
- FloPoCo
- VHDL
- GHDL
- GTKWave

## Repository Structure

- exp/rtl: RTL source files
- exp/tb: Testbenches
- exp/sim: Simulation workspace
- docs: Project documentation
- scripts: Automation scripts