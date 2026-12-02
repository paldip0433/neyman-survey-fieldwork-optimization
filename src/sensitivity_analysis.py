import numpy as np
import pandas as pd

from .config import TOTAL_SAMPLE
from .pulp_optimizer import solve_model as solve_exact
from .flexible_allocation import solve_model as solve_flexible
from .statistical_precision import stratified_variance


CAPACITY_FACTORS = [1.00, 1.05, 1.10, 1.15, 1.20, 1.30]
LAMBDA_VALUES = np.round(np.arange(0, 2.01, 0.05), 2)


def capacity_sensitivity(
    costs,
    capacities,
    targets,
    factors=CAPACITY_FACTORS,
):
    rows = []
    baseline_cost = None

    for factor in factors:
        adjusted = capacities.copy()

        adjusted["Capacity"] = np.floor(
            capacities["Capacity"] * factor + 1e-9
        ).astype(int)

        model, solution = solve_exact(
            costs, adjusted, targets
        )

        total_cost = solution["Total_Cost"].sum()
        total_capacity = adjusted["Capacity"].sum()

        if baseline_cost is None:
            baseline_cost = total_cost

        rows.append({
            "Capacity_Factor": factor,
            "Total_Capacity": total_capacity,
            "Minimum_Cost": total_cost,
            "Cost_Saving": baseline_cost - total_cost,
            "Cost_Saving_Percent":
                100 * (baseline_cost - total_cost)
                / baseline_cost,
            "Utilization_Percent":
                100 * TOTAL_SAMPLE / total_capacity,
        })

    return pd.DataFrame(rows)


def lambda_sensitivity(
    costs,
    capacities,
    targets,
    stats,
    penalties=LAMBDA_VALUES,
):
    demand = targets.set_index(
        "Stratum"
    )["Neyman_Sample"].to_dict()

    benchmark_variance = stratified_variance(
        demand, stats
    )

    _, exact_solution = solve_exact(
        costs, capacities, targets
    )

    benchmark_cost = exact_solution["Total_Cost"].sum()

    rows = []
    allocation_rows = []
    flow_rows = []

    for penalty in penalties:

        penalty = float(penalty)

        result = solve_flexible(
            costs,
            capacities,
            targets,
            stats,
            penalty,
        )

        allocation = pd.DataFrame(
            result["allocation"]
        )

        flows = pd.DataFrame(
            result["team_allocation"]
        )

        realized = allocation.set_index(
            "Stratum"
        )["Realized_Sample"].to_dict()

        deviation = sum(
            abs(realized[h] - demand[h])
            for h in demand
        )

        variance = stratified_variance(
            realized, stats
        )

        cost = float(result["cost"])

        assert sum(realized.values()) == TOTAL_SAMPLE

        rows.append({
            "Lambda": penalty,
            "Fieldwork_Cost": cost,
            "Absolute_Deviation": deviation,
            "Penalized_Objective":
                cost + penalty * deviation,
            "Estimator_Variance": variance,
            "Variance_Increase_Percent":
                100 * (variance - benchmark_variance)
                / benchmark_variance,
            "Relative_Efficiency":
                benchmark_variance / variance,
            "Cost_Saving": benchmark_cost - cost,
            "Cost_Saving_Percent":
                100 * (benchmark_cost - cost)
                / benchmark_cost,
            **realized,
        })

        allocation["Lambda"] = penalty
        flows["Lambda"] = penalty

        allocation_rows.append(allocation)
        flow_rows.append(flows)

    return (
        pd.DataFrame(rows),
        pd.concat(allocation_rows, ignore_index=True),
        pd.concat(flow_rows, ignore_index=True),
    )


def nondominated_solutions(results):
    candidates = results.drop_duplicates(
        subset=["Fieldwork_Cost", "Estimator_Variance"]
    ).reset_index(drop=True)

    efficient = []

    for i, row in candidates.iterrows():

        dominated = (
            (candidates["Fieldwork_Cost"]
             <= row["Fieldwork_Cost"] + 1e-8)
            &
            (candidates["Estimator_Variance"]
             <= row["Estimator_Variance"] + 1e-8)
            &
            (
                (candidates["Fieldwork_Cost"]
                 < row["Fieldwork_Cost"] - 1e-8)
                |
                (candidates["Estimator_Variance"]
                 < row["Estimator_Variance"] - 1e-8)
            )
        ).any()

        if not dominated:
            efficient.append(i)

    return (
        candidates.loc[efficient]
        .sort_values("Fieldwork_Cost")
        .reset_index(drop=True)
    )
