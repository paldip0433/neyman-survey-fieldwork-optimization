
import numpy as np
import pytest

from src.data_processing import load_data
from src.neyman_allocation import neyman_allocation
from src.cost_matrix import (
    stratum_costs,
    build_cost_matrix,
    get_team_capacities,
)
from src.pulp_optimizer import solve_model as solve_pulp
from src.pyomo_optimizer import solve_model as solve_pyomo


@pytest.fixture(scope="module")
def problem():
    df = load_data()
    targets = neyman_allocation(df)
    costs = build_cost_matrix(stratum_costs(df))
    capacities = get_team_capacities()

    return costs, capacities, targets


@pytest.fixture(scope="module")
def solutions(problem):
    _, pulp_solution = solve_pulp(*problem)
    _, pyomo_solution = solve_pyomo(*problem)

    return pulp_solution, pyomo_solution


def test_solver_agreement(solutions):
    a, b = solutions

    assert np.isclose(
        a["Total_Cost"].sum(),
        b["Total_Cost"].sum(),
        atol=1e-6,
        rtol=0,
    )


def test_optimal_cost(solutions):
    for solution in solutions:

        assert np.isclose(
            solution["Total_Cost"].sum(),
            6053.83,
            atol=0.01,
            rtol=0,
        )


def test_nonnegative_integer_allocation(solutions):
    for solution in solutions:

        x = solution["Allocation"].to_numpy()

        assert (x >= 0).all()
        assert np.allclose(x, np.round(x))


def test_total_interviews(solutions):
    for solution in solutions:
        assert solution["Allocation"].sum() == 300


def test_stratum_demand(problem, solutions):
    _, _, targets = problem

    expected = dict(
        zip(targets["Stratum"], targets["Neyman_Sample"])
    )

    for solution in solutions:

        actual = (
            solution.groupby("Stratum")["Allocation"]
            .sum().to_dict()
        )

        assert actual == expected


def test_team_capacity(problem, solutions):
    _, capacities, _ = problem

    limits = dict(
        zip(capacities["Team"], capacities["Capacity"])
    )

    for solution in solutions:

        used = (
            solution.groupby("Team")["Allocation"]
            .sum().to_dict()
        )

        assert all(
            used.get(team, 0) <= capacity
            for team, capacity in limits.items()
        )
