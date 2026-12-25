"""Drift detection."""
import random  # fake data

from aisvc.drift import drift_label, psi  # helpers


def test_same_distribution_is_stable():
    random.seed(1)  # repeatable
    a = [random.gauss(50, 10) for _ in range(500)]  # reference period
    b = [random.gauss(50, 10) for _ in range(500)]  # new period, same behaviour
    assert drift_label(psi(a, b)) == "stable"  # nothing changed


def test_shifted_distribution_is_major_drift():
    random.seed(1)  # repeatable
    a = [random.gauss(50, 10) for _ in range(500)]  # reference
    b = [random.gauss(80, 10) for _ in range(500)]  # users now send much longer inputs
    assert psi(a, b) > 0.25 and drift_label(psi(a, b)) == "major drift"  # clear drift
