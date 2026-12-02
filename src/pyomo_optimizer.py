import pandas as pd

from pyomo.environ import (
    ConcreteModel,
    Constraint,
    NonNegativeIntegers,
    Objective,
    Set,
    SolverFactory,
    Var,
    minimize,
    value,
)

from pyomo.opt import (
    SolverStatus,
    TerminationCondition,
)


def solve_model(costs, capacities, targets):
    teams = capacities["Team"].tolist()
    strata = targets["Stratum"].tolist()

    capacity = capacities.set_index("Team")[
        "Capacity"
    ].to_dict()

    demand = targets.set_index("Stratum")[
        "Neyman_Sample"
    ].to_dict()

    unit_cost = {
        (row.Team, row.Stratum): row.Cost
        for row in costs.itertuples()
    }

    model = ConcreteModel()

    model.TEAMS = Set(initialize=teams)
    model.STRATA = Set(initialize=strata)

    model.x = Var(
        model.TEAMS,
        model.STRATA,
        domain=NonNegativeIntegers,
    )

    model.total_cost = Objective(
        expr=sum(
            unit_cost[t, s] * model.x[t, s]
            for t in model.TEAMS
            for s in model.STRATA
        ),
        sense=minimize,
    )

    def target_rule(m, s):
        return (
            sum(m.x[t, s] for t in m.TEAMS)
            == demand[s]
        )

    model.target = Constraint(
        model.STRATA,
        rule=target_rule,
    )

    def capacity_rule(m, t):
        return (
            sum(m.x[t, s] for s in m.STRATA)
            <= capacity[t]
        )

    model.team_capacity = Constraint(
        model.TEAMS,
        rule=capacity_rule,
    )


    solver = SolverFactory("appsi_highs")

    result = solver.solve(model)

    if (
        result.solver.status != SolverStatus.ok
        or result.solver.termination_condition
        != TerminationCondition.optimal
    ):
        raise RuntimeError(
            "Pyomo did not obtain an optimal solution."
        )

    rows = []

    for t in teams:
        for s in strata:
            allocation = int(round(value(model.x[t, s])))

            rows.append(
                {
                    "Team": t,
                    "Stratum": s,
                    "Allocation": allocation,
                    "Unit_Cost": unit_cost[t, s],
                    "Total_Cost": allocation * unit_cost[t, s],
                }
            )

    solution = pd.DataFrame(rows)

    return model, solution
