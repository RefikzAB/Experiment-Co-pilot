"""All experiment math lives here. The AI never calculates."""
from math import ceil, sqrt

from scipy.stats import chisquare, norm

ALPHA, POWER = 0.05, 0.80


def sample_size(baseline, lift):
    """Visitors needed per group. Both arguments are fractions: 0.10, 0.02."""
    target = baseline + lift
    if not (0 < baseline < 1 and 0 < target < 1 and lift > 0):
        raise ValueError("baseline and baseline + lift must be between 0 and 1, lift above 0")
    mean = (baseline + target) / 2
    z_a, z_b = norm.ppf(1 - ALPHA / 2), norm.ppf(POWER)
    top = z_a * sqrt(2 * mean * (1 - mean)) + z_b * sqrt(
        baseline * (1 - baseline) + target * (1 - target))
    return ceil((top / lift) ** 2)


def days_needed(per_group, daily_visitors):
    if daily_visitors <= 0:
        raise ValueError("daily visitors must be above 0")
    return ceil(2 * per_group / daily_visitors)


def analyze(control_n, control_x, treat_n, treat_x, min_lift, planned_per_group):
    for n, x in ((control_n, control_x), (treat_n, treat_x)):
        if n <= 0 or not 0 <= x <= n:
            raise ValueError("visitors must be above 0 and conversions between 0 and visitors")
    if chisquare([control_n, treat_n]).pvalue < 0.001:
        return {"decision": None, "warning": "Uneven traffic split. Fix assignment before reading results."}

    p1, p2 = control_x / control_n, treat_x / treat_n
    diff = p2 - p1
    pooled = (control_x + treat_x) / (control_n + treat_n)
    se0 = sqrt(pooled * (1 - pooled) * (1 / control_n + 1 / treat_n))
    p_value = 2 * norm.sf(abs(diff) / se0) if se0 else 1.0
    se = sqrt(p1 * (1 - p1) / control_n + p2 * (1 - p2) / treat_n)
    margin = norm.ppf(1 - ALPHA / 2) * se
    low, high = diff - margin, diff + margin

    if se == 0:
        decision = "inconclusive"
    elif low > 0:
        decision = "ship"
    elif high < 0 or high < min_lift:
        decision = "don't ship"
    else:
        decision = "inconclusive"
    warning = None
    if min(control_n, treat_n) < planned_per_group:
        warning = "Planned sample size not reached. Treat this as an early look."
    return {"decision": decision, "lift": diff, "ci": (float(low), float(high)),
            "p_value": float(p_value), "warning": warning}
