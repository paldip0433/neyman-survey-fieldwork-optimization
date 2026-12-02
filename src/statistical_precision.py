import numpy as np


def get_stratum_statistics(survey):
    stats = (
        survey.groupby("Stratum")
        .agg(
            N_h=("Respondent_ID", "count"),
            S_h=("Monthly_Income", "std"),
        )
        .reset_index()
    )

    stats["S2_h"] = stats["S_h"] ** 2

    return stats


def stratified_variance(allocation, stats):
    """Variance with finite population correction."""

    population_size = stats["N_h"].sum()
    variance = 0.0

    for row in stats.itertuples():
        n_h = allocation[row.Stratum]
        N_h = row.N_h
        S2_h = row.S2_h

        if n_h <= 0:
            return np.inf

        if n_h > N_h:
            raise ValueError(
                f"Allocation exceeds population: {row.Stratum}"
            )

        W_h = N_h / population_size
        fpc = 1 - n_h / N_h

        variance += (
            W_h ** 2
            * fpc
            * S2_h
            / n_h
        )

    return variance


def variance_increase(variance, benchmark):
    return 100 * (variance - benchmark) / benchmark


def relative_efficiency(variance, benchmark):
    return benchmark / variance
