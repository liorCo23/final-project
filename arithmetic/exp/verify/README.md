# EXP FP16 Verification Methodology and Results

## Current Verification Infrastructure

The EXP verification environment supports independent GHDL baseline
verification and automated mixed-language XSim verification.

The tested XSim configuration uses:

- WSL2 Ubuntu.
- Windows AMD Vivado Simulator 2024.2.0.
- Bash 5.3.9.
- Python 3.14.4.

## Verification Software

### EXP-Specific Components

| File | Responsibility |
|---|---|
| `run.sh` | Original GHDL baseline verification |
| `run_xsim.sh` | Automated mixed-language XSim verification |
| `vectors.py` | FP16 stimulus and mathematical reference generation |
| `analyze.py` | Independent numerical accuracy analysis |
| `compare_outputs.py` | Bit-exact hardware output equivalence |
| `tests/test_compare_outputs.py` | Equivalence checker unit and integration tests |
| `tests/test_run_xsim.py` | Automated Bash runner tests |

### Shared Verification Components

| File | Responsibility |
|---|---|
| `checks.sh` | Shared validation and infrastructure error handling |
| `logging.sh` | Consolidated logging and terminal verbosity |
| `experiments.sh` | Sequential experiment allocation |
| `present_failures.py` | Grouped numerical failure presentation |

See the [shared verification infrastructure](../../common/README.md)
for implementation details.

## Verification Execution

Execute from the repository root.

### Regression Verification

```bash
./arithmetic/exp/verify/run_xsim.sh --mode regression
```

### Strict Verification

```bash
./arithmetic/exp/verify/run_xsim.sh --mode strict
```

### Command-Line Interface

```bash
./arithmetic/exp/verify/run_xsim.sh --help
```

| Argument | Supported Values | Default |
|---|---|---|
| `--mode` | `strict`, `regression` | `strict` |
| `--verbosity` | `quiet`, `normal`, `verbose` | `normal` |
| `--failure-limit` | Nonnegative integer or `all` | Depends on verbosity |
| `--help` | Display usage information | Disabled |

### Verification Policies

| Requirement | Strict Mode | Regression Mode |
|---|---|---|
| Successful infrastructure execution | Required | Required |
| Valid simulation and analysis artifacts | Required | Required |
| Bit-exact GHDL baseline equivalence | Required | Required |
| Zero strict numerical mismatches | Required | Reported but not required |

### Terminal Verbosity

| Verbosity | Terminal Behavior |
|---|---|
| Quiet | Essential verification results and errors |
| Normal | Concise verification stage summaries, smoke-test vectors and numerical failure presentation |
| Verbose | Complete verification diagnostic output |

Terminal verbosity does not alter the underlying numerical datasets
or verification policy.

### Exhaustive Failure Presentation

Numerical failures are grouped by vector and hardware lane.

Display five failing vectors:

```bash
./arithmetic/exp/verify/run_xsim.sh \
    --mode regression \
    --verbosity normal \
    --failure-limit 5
```

Display the failure summary without individual failing vectors:

```bash
./arithmetic/exp/verify/run_xsim.sh \
    --mode regression \
    --verbosity normal \
    --failure-limit 0
```

Display all failing vectors:

```bash
./arithmetic/exp/verify/run_xsim.sh \
    --mode regression \
    --verbosity verbose \
    --failure-limit all
```

Normal verbosity defaults to displaying up to 20 failing vectors.
Verbose verbosity defaults to complete failure presentation.
Quiet verbosity suppresses individual failure presentation.

All numerical failure records remain preserved in the consolidated
diagnostic log and the complete `failures.tsv` dataset.

### Exit Codes

| Code | Meaning |
|---:|---|
| 0 | Selected verification policy satisfied |
| 1 | Selected verification policy not satisfied |
| 2 | Infrastructure or configuration failure |

The current EXP implementation returns 0 in regression mode and
1 in strict mode when infrastructure execution and hardware
equivalence complete successfully.

Unexpected execution failures are classified as infrastructure
failures rather than numerical verification failures.

## Current Numerical Verification Results

| Metric | Recorded Result |
|---|---:|
| Hardware lanes | 8 |
| Test vectors | 8,198 |
| Output comparisons | 65,584 |
| Strict numerical matches | 63,789 |
| Strict numerical mismatches | 1,795 |
| Failing vectors | 1,614 |
| Strict numerical match rate | 97.263% |
| Maximum measured ULP error | 1 |
| GHDL-XSim output equivalence | 100% |

All 65,584 evaluated hardware output encodings matched bit-for-bit
between the original GHDL baseline and Vivado XSim.

This establishes simulator equivalence for the recorded experiments,
not mathematical correctness of every hardware output.

## Experiment Traceability

### Simulation Workspaces

Each XSim execution creates an isolated temporary simulation workspace.

The default Windows-accessible workspace root is:

```text
/mnt/c/final_project_sim/exp_automated/
```

An example simulation workspace identifier is:

```text
run_5BHuND5y
```

### Persistent Experiment Identification

Exported experiments use independent sequential identifiers:

```text
exp_run_000001
exp_run_000002
exp_run_000003
```

Experiment numbers are allocated when the verification pipeline
reaches artifact export.

Persistent sequence counters and exclusive filesystem locking
protect experiment history against duplicate identifier allocation.

Existing randomly named historical experiments are preserved.

### Experiment Artifacts

Completed verification experiments export six files:

```text
arithmetic/exp/build/xsim_automated/
└── exp_run_000001/
    ├── exp_run_000001.log
    ├── vectors.txt
    ├── actual.txt
    ├── failures.tsv
    ├── verification_report.json
    └── verification_report.txt
```

| Artifact | Description |
|---|---|
| `vectors.txt` | Stimulus and expected reference outputs |
| `actual.txt` | Simulated hardware output encodings |
| `failures.tsv` | Complete numerical failure records |
| `exp_run_000001.log` | Consolidated diagnostic log |
| `verification_report.json` | Machine-readable experiment report |
| `verification_report.txt` | Human-readable experiment report |

Infrastructure failures that occur before export may retain their
diagnostics in a temporary log instead of producing a complete
numbered experiment.

### Consolidated Diagnostic Logging

The runner preserves the contents of ten internal simulation and
analysis logs within a single consolidated diagnostic log.

All expected internal log contents are validated before redundant
internal logs are removed.

If complete content preservation cannot be established, the cleanup
is rejected and original logs are retained.

Log-content preservation permits equivalent Windows CRLF and Linux LF
line endings.

### Persistent Verification Reports

The reports record:

- Experiment identifiers and timestamps.
- Repository metadata.
- Execution environment versions.
- Five HDL source fingerprints.
- Eight verification software fingerprints.
- GHDL baseline fingerprints.
- Numerical verification results.
- Numerical accuracy metrics.
- Hardware output equivalence results.
- Final verification policy and exit code.
- Exported artifact information.

Git information is inspected for experiment provenance only.
The runner does not stage, commit, push or merge repository changes.

## Experiment Reproducibility

Complete XSim experiments have been evaluated using:

- Regression mode with normal verbosity.
- Strict mode with quiet verbosity.
- Regression mode with verbose verbosity.

Byte-exact reproducibility was independently established for:

- `vectors.txt`
- `actual.txt`
- `failures.tsv`

The sequential experiment allocation and consolidated diagnostic log
changes also reproduced the previously validated numerical datasets.

## Automated Verification Software Tests

### EXP Verification Tests

```bash
python3 -m unittest discover \
    -s arithmetic/exp/verify/tests \
    -v
```

### Shared Verification Tests

```bash
python3 -m unittest discover \
    -s arithmetic/common/verify/tests \
    -v
```

### Recorded Testing Checkpoint

| Test Suite | Passing Tests |
|---|---:|
| Hardware output equivalence checker | 54 |
| XSim verification runner | 76 |
| Shared logging | 15 |
| Numerical failure presentation | 12 |
| Experiment allocation | 10 |
| Total | 167 |

The automated tests cover input validation, numerical summary
validation, command-line argument handling, diagnostic logging,
failure presentation, exit-code classification, safe log cleanup,
sequential experiment management and export integration.

## Future Verification Improvements

- Further modularization of reusable verification components.
- Support for controlled evaluation of intentional RTL accuracy improvements.
- Extension of the verification methodology to additional arithmetic units.
- Hardware synthesis and implementation benchmarking.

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
