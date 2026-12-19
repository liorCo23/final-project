# EXP FP16 Verification Methodology and Results

## Current Verification Infrastructure

The EXP verification environment supports independent GHDL
baseline verification and automated mixed-language XSim verification.

The tested XSim configuration uses:

- WSL2 Ubuntu.
- Windows AMD Vivado Simulator 2024.2.0.
- Bash 5.3.9.
- Python 3.14.4.

### Verification Software

| File | Responsibility |
|---|---|
| `run.sh` | Original GHDL baseline verification |
| `run_xsim.sh` | Automated mixed-language XSim verification |
| `vectors.py` | FP16 stimulus and mathematical reference generation |
| `analyze.py` | Independent numerical accuracy analysis |
| `compare_outputs.py` | Bit-exact hardware output equivalence |
| `tests/test_compare_outputs.py` | Equivalence checker unit and integration tests |
| `tests/test_run_xsim.py` | Automated Bash runner tests |

## Verification Execution

From the repository root:

```bash
./arithmetic/exp/verify/run_xsim.sh --mode regression
```

```bash
./arithmetic/exp/verify/run_xsim.sh --mode strict
```

### Verification Policies

| Requirement | Strict Mode | Regression Mode |
|---|---|---|
| Successful infrastructure execution | Required | Required |
| Valid simulation and analysis artifacts | Required | Required |
| Bit-exact GHDL baseline equivalence | Required | Required |
| Zero strict numerical mismatches | Required | Reported but not required |

### Exit Codes

| Code | Meaning |
|---:|---|
| 0 | Selected verification policy satisfied |
| 1 | Selected verification policy not satisfied |
| 2 | Infrastructure or configuration failure |

The current EXP implementation returns 0 in regression mode
and 1 in strict mode when infrastructure execution and hardware
equivalence complete successfully.

## Simulator Equivalence Results

| Simulation Environment | Strict Matches | Strict Mismatches |
|---|---:|---:|
| Original GHDL baseline | 63,789 | 1,795 |
| Vivado XSim | 63,789 | 1,795 |

All 65,584 hardware output encodings matched bit-for-bit between
the evaluated GHDL and XSim simulations.

This establishes simulator equivalence for the recorded experiment,
not mathematical correctness of every hardware output.

## Experiment Traceability

Each XSim execution creates an isolated simulation workspace.

The default Windows-accessible workspace root on the development
workstation is:

```text
/mnt/c/final_project_sim/exp_automated/
```

Validated experimental results are exported to:

```text
arithmetic/exp/build/xsim_automated/run_<identifier>/
```

The recorded successful runs exported 15 files:

- Three numerical datasets.
- Ten simulation and analysis logs.
- Two persistent verification reports.

The reports record experiment timestamps, repository metadata,
execution environment versions, hardware source fingerprints,
verification software fingerprints, numerical accuracy metrics,
hardware equivalence results and final verification policy.

Git information is inspected for provenance only. The runner
does not stage, commit, push or merge repository changes.

## Automated Verification Software Tests

Run the test suite using:

```bash
python3 -m unittest discover \
    -s arithmetic/exp/verify/tests \
    -v
```

### Recorded Testing Checkpoint

| Test Suite | Passing Tests |
|---|---:|
| Hardware output equivalence checker | 54 |
| XSim verification runner | 40 |
| Total | 94 |

The completed runner tests cover initialization, file validation,
summary extraction, command-line argument handling and numerical
metric extraction.

Additional corruption detection and verification policy tests
remain planned.

## Future Verification Improvements

- Centralized logging with configurable verbosity.
- Concise terminal stage reporting.
- Detailed scalar and parallel test result tables.
- Configurable display of exhaustive numerical mismatches.
- Modularization of reusable verification components.
- Support for evaluating intentional hardware accuracy improvements.

---

## Original GHDL Verification Baseline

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
