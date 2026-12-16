#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build/exp8
cd build/exp8
: > actual.txt
python3 ../../verify/vectors.py
flags=(--std=08 -fsynopsys)
ghdl -a "${flags[@]}" ../../rtl/exp_fp16{,x8}.vhdl ../../tb/tb_exp_fp16{,x8,x8_vectors}.vhdl
for tb in tb_exp_fp16 tb_exp_fp16x8 tb_exp_fp16x8_vectors; do
    ghdl -e "${flags[@]}" "$tb"
    status=0
    ghdl -r "${flags[@]}" "$tb" --assert-level=error --ieee-asserts=disable-at-0 || status=$?
    if [[ $tb == tb_exp_fp16x8_vectors ]]; then
        python3 ../../verify/analyze.py
    fi
    if ((status)); then exit "$status"; fi
done
