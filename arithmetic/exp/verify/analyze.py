"""Check simulation completeness, classify failures and measure finite errors."""
from collections import Counter
from math import exp, fsum
from vectors import value, vectors

counts = Counter()
metrics = {"ULP": [], "absolute": [], "relative": []}
failed = [0] * 8
bad_rows = 0

with open("vectors.txt") as inputs, open("actual.txt") as outputs, open(
        "failures.tsv", "w") as log:
    print("vector", "lane", "input", "expected", "actual", "reason", sep="\t", file=log)
    for n, (row, line, results) in enumerate(
            zip(vectors(), inputs, outputs, strict=True), 1):
        pairs = [int(s, 16) for s in line.split()]
        if pairs[::2] != row or len(pairs) != 16:
            raise ValueError(f"Invalid input row {n}")
        before = sum(failed)
        for lane, (x, e, raw) in enumerate(
                zip(row, pairs[1::2], results.split(), strict=True)):
            reason = None
            try:
                a = int(raw, 16)
            except ValueError:
                reason = "unknown"
            else:
                if e == 0x7E00:
                    if a & 0x7FFF < 0x7E00:
                        reason = "expected quiet NaN"
                elif e == 0x7C00 or (a & 0x7FFF) >= 0x7C00:
                    if a != e:
                        reason = "nonfinite mismatch"
                elif a & 0x8000:
                    reason = "invalid negative sign"
                else:
                    delta = abs(value(a) - value(e))
                    metrics["ULP"].append(abs(a - e))
                    metrics["absolute"].append(delta)
                    if e:
                        metrics["relative"].append(delta / value(e))
                    if a != e:
                        reason = f"{a - e:+d} ULP"
                        if abs(a - e) == 1:
                            lo, hi = sorted((value(a), value(e)))
                            if not lo < exp(value(x)) < hi:
                                reason += " outside bracketing pair"
            if reason:
                failed[lane] += 1
                counts[reason] += 1
                print(n, lane, f"{x:04X}", f"{e:04X}", raw, reason, sep="\t", file=log)
        bad_rows += sum(failed) != before

print(f"Vectors: {n - bad_rows} pass, {bad_rows} fail")
print(f"Lanes: {8*n - sum(failed)} pass, {sum(failed)} fail", failed)
print(dict(counts))
for name, samples in metrics.items():
    if samples:
        print(f"{name}: n={len(samples)} max={max(samples):.10g} "
              f"mean={fsum(samples)/len(samples):.10g}")
raise SystemExit(int(any(failed)))
