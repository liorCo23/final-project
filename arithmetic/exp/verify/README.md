# EXP×8 verification report

Run `bash arithmetic/exp/verify/run.sh` from the repository root with Python 3.10+
and GHDL (tested with Python 3.14.4 and GHDL 5.0.1, VHDL-2008,
`-fsynopsys`). The script builds in ignored `arithmetic/exp/build/exp8/`, regenerating
`vectors.txt`, `actual.txt` and `failures.tsv`. Rows start at 1 and lanes at 0
(least significant slice first). Only time-zero IEEE library assertions are
suppressed. **The current strict run exits 1** after collecting all errors.

## Coverage and criteria

Six directed vectors cover signed zeros, subnormals, minimum normals,
small and large magnitudes, signed infinities, quiet and signaling NaNs,
and neighborhoods of overflow, normal/subnormal and rounding-to-zero
transitions. Another 8,192 vectors use seed `0xE8F16` to shuffle every
binary16 encoding without replacement across the eight lanes. Each lane
gets a distinct input per vector. Coverage is exhaustive across lanes
collectively, not per lane or over all 128-bit combinations.

Python decodes binary16 with struct, computes math.exp and rounds to nearest
binary16 with ties to even. Outside [-18, 12] the result is necessarily +0
or +infinity for non-NaNs. Within that interval all results passed an
independent 60-digit Decimal exponential check against rounding midpoints.
VHDL samples after 20 ns and requires exact bits except that any quiet NaN
is accepted for NaN. Unknown bits fail. NaN payloads, exception flags and
physical timing are outside scope.

## Local results

The original scalar and parallel benches passed 7/7 and 8/8 with their
existing two-step allowance. The new strict bench completed at 163,960 ns.

| Unit | Total | Pass | Fail |
|---|---:|---:|---:|
| Vectors, all lanes required | 8,198 | 6,584 | 1,614 |
| Lane checks | 65,584 | 63,789 | 1,795 |
| Expected quiet NaN | 2,050 | 2,050 | 0 |
| Expected +infinity | 12,924 | 12,924 | 0 |
| Expected +zero | 12,209 | 12,209 | 0 |

Errors include exact matches and repeated directed cases. ULP is the
distance in representable steps between nonnegative finite encodings.
Absolute error uses decoded values. Relative error divides absolute error
by the nonzero rounded reference. Nonfinite pairs are classified separately.

| Metric | Samples | Maximum | Mean |
|---|---:|---:|---:|
| ULP | 50,610 | 1 | 0.035467299 |
| Absolute | 50,610 | 32 | 0.004935744 |
| Relative | 38,401 | 0.007407407 | 0.000026676 |

## Diagnosis and review decision

VHDL and Python agreed on 1,795 mismatches, with 1,529 high and 266 low.
Every mismatch selected the other adjacent half bracketing math.exp.
For input `3244`, exp(0.19580078125) is about 1.21628457. The nearer half
is 1.2158203125 (`3CDD`), while RTL returned 1.216796875 (`3CDE`).
Maximum absolute error occurred at `4976` (55,360 versus 55,392).
Maximum relative error occurred at `C9DD` (subnormal `0087` versus `0088`).

This pattern is consistent with approximation and final rounding in the
generated scalar datapath. The wrapper only connects slices. No evidence
of lane misrouting, special-value defects or reference rounding errors
appeared. The precise internal source of each rounding difference was
not isolated. The observed one-step bound is not a documented accuracy
guarantee. The existing benches' two-step allowance was not adopted.
Ready for supervisor review as an approximation. Correct rounding remains
unmet and requires a core change if it is a project requirement.
