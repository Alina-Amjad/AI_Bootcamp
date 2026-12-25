"""Simple drift checks: has the input data changed compared with a reference period?"""
import math  # logarithm


def psi(reference: list[float], current: list[float], bins: int = 5) -> float:
    """Population Stability Index. Rule of thumb: < 0.1 stable, 0.1 to below 0.25 some drift, >= 0.25 big drift."""
    lo = min(reference)
    hi = max(reference)
    width = (hi - lo) / bins if hi != lo else 1.0
    edges = [lo + i * width for i in range(bins + 1)]

    ref_counts = [0] * bins
    cur_counts = [0] * bins

    for values, counts in ((reference, ref_counts), (current, cur_counts)):
        for v in values:
            if v <= edges[1]:
                counts[0] += 1
            elif v >= edges[-2]:
                counts[-1] += 1
            else:
                for i in range(1, bins - 1):
                    if edges[i] <= v < edges[i + 1]:
                        counts[i] += 1
                        break

    total = 0.0
    for r_cnt, c_cnt in zip(ref_counts, cur_counts):
        ref = r_cnt / len(reference)
        cur = c_cnt / len(current)
        if ref == 0:
            ref = 0.0001
        if cur == 0:
            cur = 0.0001
        total += (cur - ref) * math.log(cur / ref)

    return round(total, 4)


def drift_label(value: float) -> str:
    """Turn a PSI value into a word an on-call engineer understands."""
    if value < 0.1:  # small change
        return "stable"
    if value < 0.25:
        return "moderate drift"
    return "major drift"
