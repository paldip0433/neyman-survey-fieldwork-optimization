import pandas as pd

from .config import TEAM_FACTOR, TEAM_CAPACITY


def stratum_costs(df):
    summary = (
        df.groupby("Stratum")
        .agg(
            Avg_Interview_Cost=("Interview_Cost", "mean"),
            Avg_Distance=("GPS_Distance_km", "mean"),
            Avg_Interview_Time=("Survey_Time_Min", "mean"),
            Avg_Travel_Difficulty=("Travel_Difficulty", "mean"),
        )
        .reset_index()
    )

    summary["Base_Cost"] = (
        summary["Avg_Interview_Cost"]
        + 0.10 * summary["Avg_Distance"]
        + 0.03 * summary["Avg_Interview_Time"]
        + 0.25 * summary["Avg_Travel_Difficulty"]
    )

    return summary


def build_cost_matrix(base_cost):
    rows = []

    base = dict(
        zip(
            base_cost["Stratum"],
            base_cost["Base_Cost"],
        )
    )

    for team, factors in TEAM_FACTOR.items():
        for stratum, factor in factors.items():
            rows.append({
                "Team": team,
                "Stratum": stratum,
                "Cost": round(base[stratum] * factor, 2),
            })

    return pd.DataFrame(rows)


def get_team_capacities():
    return pd.DataFrame({
        "Team": list(TEAM_CAPACITY.keys()),
        "Capacity": list(TEAM_CAPACITY.values()),
    })
