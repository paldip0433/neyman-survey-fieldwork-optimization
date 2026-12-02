import numpy as np

from .config import TOTAL_SAMPLE
from .data_processing import summarize_strata


def largest_remainder(values, total):
    values = np.asarray(values, dtype=float)

    base = np.floor(values).astype(int)
    remainder = int(total - base.sum())

    fractions = values - base
    order = np.argsort(-fractions)

    for i in order[:remainder]:
        base[i] += 1

    return base


def neyman_allocation(df, total_sample=TOTAL_SAMPLE):
    summary = summarize_strata(df)

    summary["N_times_S"] = (
        summary["Population"] * summary["Std_Income"]
    )

    denominator = summary["N_times_S"].sum()

    if denominator <= 0:
        raise ValueError("Invalid Neyman allocation weights.")

    raw = (
        total_sample
        * summary["N_times_S"]
        / denominator
    )

    summary["Neyman_Sample"] = largest_remainder(
        raw.to_numpy(),
        total_sample,
    )

    if summary["Neyman_Sample"].sum() != total_sample:
        raise ValueError("Sample size mismatch.")

    if (summary["Neyman_Sample"] >
        summary["Population"]).any():
        raise ValueError("Allocation exceeds stratum population.")

    return summary
