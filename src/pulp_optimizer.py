import pandas as pd
import pulp


def solve_model(costs, capacities, targets):
    teams = capacities["Team"].tolist()
    strata = targets["Stratum"].tolist()

    capacity = capacities.set_index("Team")[
        "Capacity"
    ].to_dict()

    demand = targets.set_index("Stratum")[
        "Neyman_Sample"
    ].to_dict()

    cost = {
        (row.Team, row.Stratum): row.Cost
        for row in costs.itertuples()
    }

    if sum(capacity.values()) < sum(demand.values()):
        raise ValueError(
            "The model is infeasible: total capacity "
            "is smaller than total demand."
        )

    model = pulp.LpProblem(
        "Survey_Fieldwork_Allocation",
        pulp.LpMinimize,
    )

    x = pulp.LpVariable.dicts(
        "interviews",
        (teams, strata),
        lowBound=0,
        cat=pulp.LpInteger,
    )

    model += pulp.lpSum(
        cost[t, s] * x[t][s]
        for t in teams
        for s in strata
    ), "Total_Fieldwork_Cost"

    for s in strata:
        model += (
            pulp.lpSum(x[t][s] for t in teams)
            == demand[s],
            f"Target_{s}",
        )

    for t in teams:
        model += (
            pulp.lpSum(x[t][s] for s in strata)
            <= capacity[t],
            f"Capacity_{t}",
        )

    solver = pulp.PULP_CBC_CMD(msg=False)
    model.solve(solver)

    if pulp.LpStatus[model.status] != "Optimal":
        raise RuntimeError(
            "No optimal solution found. "
            f"Solver status: {pulp.LpStatus[model.status]}"
        )

    rows = []

    for t in teams:
        for s in strata:
            allocation = int(round(pulp.value(x[t][s])))

            rows.append(
                {
                    "Team": t,
                    "Stratum": s,
                    "Allocation": allocation,
                    "Unit_Cost": cost[t, s],
                    "Total_Cost": allocation * cost[t, s],
                }
            )

    solution = pd.DataFrame(rows)

    return model, solution
