
import numpy as np
import pytest

from src.data_processing import load_data
from src.neyman_allocation import neyman_allocation
from src.cost_matrix import (
    stratum_costs,
    build_cost_matrix,
    get_team_capacities,
)
from src.statistical_precision import get_stratum_statistics
from src.sensitivity_analysis import (
    capacity_sensitivity,
    lambda_sensitivity,
    nondominated_solutions,
)


@pytest.fixture(scope="module")
def problem():
    df = load_data()

    targets = neyman_allocation(df)
    costs = build_cost_matrix(stratum_costs(df))
    capacities = get_team_capacities()
    stats = get_stratum_statistics(df)

    return costs, capacities, targets, stats


@pytest.fixture(scope="module")
def capacity_results(problem):
    costs, capacities, targets, _ = problem

    return capacity_sensitivity(
        costs, capacities, targets
    )


@pytest.fixture(scope="module")
def lambda_results(problem):
    results, _, _ = lambda_sensitivity(*problem)

    return results


def test_capacity_scenarios(capacity_results):
    assert len(capacity_results) == 6


def test_capacity_monotonicity(capacity_results):
    costs = capacity_results.sort_values(
        "Capacity_Factor"
    )["Minimum_Cost"]

    assert (np.diff(costs) <= 1e-6).all()


def test_capacity_expansion_cost(capacity_results):
    row = capacity_results.loc[
        np.isclose(capacity_results["Capacity_Factor"], 1.30)
    ].iloc[0]

    assert np.isclose(
        row["Minimum_Cost"], 5959.74,
        atol=0.01, rtol=0
    )


def test_lambda_scenarios(lambda_results):
    assert len(lambda_results) == 41


def test_penalty_deviation_monotonicity(lambda_results):
    deviation = lambda_results.sort_values(
        "Lambda"
    )["Absolute_Deviation"]

    assert (np.diff(deviation) <= 1e-6).all()


def test_penalty_cost_monotonicity(lambda_results):
    costs = lambda_results.sort_values(
        "Lambda"
    )["Fieldwork_Cost"]

    assert (np.diff(costs) >= -1e-6).all()


def test_flexible_sample_size(lambda_results):
    total = lambda_results[
        ["Rural", "Semi-Urban", "Urban"]
    ].sum(axis=1)

    assert (total == 300).all()


def test_zero_penalty(lambda_results):
    row = lambda_results.loc[
        np.isclose(lambda_results["Lambda"], 0)
    ].iloc[0]

    assert np.isclose(
        row["Fieldwork_Cost"], 6031.24,
        atol=0.01, rtol=0
    )

    assert row["Absolute_Deviation"] == 30

    assert np.isclose(
        row["Variance_Increase_Percent"],
        4.0423, atol=0.001, rtol=0
    )


def test_exact_neyman_penalty(lambda_results):
    exact = lambda_results.loc[
        lambda_results["Absolute_Deviation"] == 0
    ]

    assert not exact.empty

    assert np.isclose(exact["Lambda"].min(), 0.90)

    assert np.allclose(
        exact["Fieldwork_Cost"], 6053.83,
        atol=0.01, rtol=0
    )


def test_nondominated_solutions(lambda_results):
    frontier = nondominated_solutions(lambda_results)

    assert len(frontier) == 4

    for _, row in frontier.iterrows():

        cost = lambda_results["Fieldwork_Cost"]
        variance = lambda_results["Variance_Increase_Percent"]

        c = row["Fieldwork_Cost"]
        v = row["Variance_Increase_Percent"]

        dominates = (
            (cost <= c + 1e-8)
            & (variance <= v + 1e-8)
            & (
                (cost < c - 1e-8)
                | (variance < v - 1e-8)
            )
        )

        assert not dominates.any()
