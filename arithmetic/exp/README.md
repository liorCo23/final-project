# FP16 exponential

The combinational FloPoCo core `IEEEFPExp_5_10_comb_uid2` in
[exp_fp16.vhdl](rtl/exp_fp16.vhdl) computes an approximation to exp(x)
for one binary16 input. [exp_fp16x8](rtl/exp_fp16x8.vhdl) instantiates
eight copies in parallel. Lane i occupies bits 16i+15 through 16i on both
128-bit ports X and R. Lane 0 occupies the least significant 16 bits.

## Reproduce verification

From the repository root, use Bash, Python 3.10+ (standard library only)
and GHDL with VHDL-2008 and Synopsys package support.

```bash
bash arithmetic/exp/verify/run.sh
```

The runner compiles the core and wrapper, runs both smoke tests and then
checks 8,198 vectors against a rounded binary16 reference. Generated inputs,
outputs and the mismatch log (`failures.tsv`) are in `arithmetic/exp/build/exp8/`.

## Results and limitations

Both smoke tests passed (7 scalar checks and 8 parallel checks). The strict
test **exits 1**. Of 65,584 lane checks, 63,789 passed and 1,795 differed
by one representable step. The maximum observed finite error was **1 ULP**
and the mean was 0.03547 ULP. All expected NaN, infinity and zero cases passed.

The sweep covers every binary16 input across the eight lanes collectively.
Correct rounding fails for some inputs. The measured maximum is no guarantee
for other builds. Simulation does not establish hardware timing or full IEEE
754 compliance. See the [verification report](verify/README.md) for the
reference model, special-value criteria and error statistics.
