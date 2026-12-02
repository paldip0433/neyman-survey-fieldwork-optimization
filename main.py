
import numpy as np
import pandas as pd

from src.config import RESULTS_DIR, TOTAL_SAMPLE, ensure_directories
from src.data_processing import load_data, validate_data
from src.neyman_allocation import neyman_allocation
from src.cost_matrix import (
    stratum_costs,
    build_cost_matrix,
    get_team_capacities,
)
from src.statistical_precision import (
    get_stratum_statistics,
    stratified_variance,
    variance_increase,
)
from src.pulp_optimizer import solve_model as solve_pulp
from src.pyomo_optimizer import solve_model as solve_pyomo
from src.flexible_allocation import solve_model as solve_flexible
from src.sensitivity_analysis import (
    capacity_sensitivity,
    lambda_sensitivity,
    nondominated_solutions,
)
from src.visualization import generate_all_figures


def save_result(df, filename):
    df.to_csv(RESULTS_DIR / filename, index=False)


def main():

    ensure_directories()

    survey = load_data()
    validate_data(survey)

    print("Dataset shape:", survey.shape)

    targets = neyman_allocation(survey)
    base_costs = stratum_costs(survey)
    costs = build_cost_matrix(base_costs)
    capacities = get_team_capacities()
    stats = get_stratum_statistics(survey)

    save_result(targets, "neyman_allocation.csv")
    save_result(base_costs, "stratum_cost_summary.csv")
    save_result(costs, "cost_matrix.csv")
    save_result(capacities, "team_capacity.csv")
    save_result(stats, "stratum_statistics.csv")

    target_allocation = dict(
        zip(targets["Stratum"], targets["Neyman_Sample"])
    )

    benchmark = stratified_variance(
        target_allocation, stats
    )

    print("\nNeyman allocation")
    print(targets.to_string(index=False))

    print(f"\nBenchmark variance: {benchmark:,.4f}")

    _, pulp_solution = solve_pulp(
        costs, capacities, targets
    )

    _, pyomo_solution = solve_pyomo(
        costs, capacities, targets
    )

    pulp_cost = pulp_solution["Total_Cost"].sum()
    pyomo_cost = pyomo_solution["Total_Cost"].sum()

    save_result(pulp_solution, "optimal_allocation.csv")
    save_result(pyomo_solution, "pyomo_allocation.csv")

    if not np.isclose(
        pulp_cost, pyomo_cost, atol=1e-6, rtol=0
    ):
        raise RuntimeError("Solver objectives do not match.")

    comparison = pd.DataFrame({
        "Solver": ["PuLP (CBC)", "Pyomo (HiGHS)"],
        "Status": ["Optimal", "Optimal"],
        "Minimum_Cost": [pulp_cost, pyomo_cost],
    })

    save_result(comparison, "solver_comparison.csv")

    print("\nSolver comparison")
    print(comparison.to_string(index=False))

    used = (
        pulp_solution.groupby("Team")["Allocation"]
        .sum()
        .rename("Used")
        .reset_index()
    )

    utilization = capacities.merge(
        used, on="Team", how="left"
    )

    utilization["Used"] = (
        utilization["Used"].fillna(0).astype(int)
    )

    utilization["Unused"] = (
        utilization["Capacity"] - utilization["Used"]
    )

    utilization["Utilization_Percent"] = (
        100 * utilization["Used"]
        / utilization["Capacity"]
    )

    save_result(utilization, "team_utilization.csv")

    print("\nTeam utilization")
    print(utilization.to_string(index=False))

    flexible_rows = []

    for penalty in [0.0, 0.9, 2.0]:

        result = solve_flexible(
            costs, capacities, targets, stats, penalty
        )

        flexible_rows.append({
            "Lambda": penalty,
            "Fieldwork_Cost": result["cost"],
            "Absolute_Deviation": result["deviation"],
            "Variance": result["variance"],
            "Variance_Increase_Percent": variance_increase(
                result["variance"], benchmark
            ),
        })

    save_result(
        pd.DataFrame(flexible_rows),
        "flexible_model_validation.csv"
    )

    capacity_results = capacity_sensitivity(
        costs, capacities, targets
    )

    save_result(
        capacity_results, "capacity_sensitivity.csv"
    )

    lambda_results, stratum_results, team_results = (
        lambda_sensitivity(
            costs, capacities, targets, stats
        )
    )

    save_result(
        lambda_results, "lambda_sensitivity.csv"
    )

    save_result(
        stratum_results, "lambda_stratum_allocations.csv"
    )

    save_result(
        team_results, "lambda_team_allocations.csv"
    )

    frontier = nondominated_solutions(lambda_results)

    save_result(
        frontier, "cost_precision_frontier.csv"
    )

    print("\nCapacity sensitivity")
    print(capacity_results.to_string(index=False))

    print("\nNondominated tested solutions")
    print(frontier.to_string(index=False))

    figures = generate_all_figures()

    print("\nProject summary")
    print(f"Total interviews: {TOTAL_SAMPLE}")
    print(f"Minimum fieldwork cost: {pulp_cost:,.2f}")
    print(f"Benchmark variance: {benchmark:,.4f}")
    print(f"Capacity scenarios: {len(capacity_results)}")
    print(f"Penalty scenarios: {len(lambda_results)}")
    print(f"Nondominated solutions: {len(frontier)}")
    print(f"Figures generated: {len(figures)}")

    print("\nPipeline completed successfully.")


if __name__ == "__main__":
    main()
