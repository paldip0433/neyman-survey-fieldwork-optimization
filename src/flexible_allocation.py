import numpy as np
import pulp

from .config import TOTAL_SAMPLE, MAX_DEVIATION
from .statistical_precision import stratified_variance


def solve_model(
    costs,
    capacities,
    targets,
    stats,
    penalty,
):

    teams = capacities["Team"].tolist()
    strata = targets["Stratum"].tolist()

    capacity = (
        capacities
        .set_index("Team")["Capacity"]
        .to_dict()
    )

    target = (
        targets
        .set_index("Stratum")["Neyman_Sample"]
        .to_dict()
    )

    unit_cost = {
        (row.Team, row.Stratum): row.Cost
        for row in costs.itertuples()
    }

    if sum(capacity.values()) < TOTAL_SAMPLE:
        raise ValueError(
            "Total team capacity is smaller than "
            "the required sample size."
        )

    model = pulp.LpProblem(
        f"Flexible_Neyman_lambda_{penalty}",
        pulp.LpMinimize,
    )

    # Interviews assigned from team t to stratum s
    x = pulp.LpVariable.dicts(
        "interviews",
        (teams, strata),
        lowBound=0,
        cat=pulp.LpInteger,
    )

    # Positive and negative deviations from Neyman targets
    d_plus = pulp.LpVariable.dicts(
        "over_target",
        strata,
        lowBound=0,
        cat=pulp.LpContinuous,
    )

    d_minus = pulp.LpVariable.dicts(
        "under_target",
        strata,
        lowBound=0,
        cat=pulp.LpContinuous,
    )

    fieldwork_cost = pulp.lpSum(
        unit_cost[t, s] * x[t][s]
        for t in teams
        for s in strata
    )

    total_deviation = pulp.lpSum(
        d_plus[s] + d_minus[s]
        for s in strata
    )

    # Objective:
    # operational cost + penalty for departing from Neyman
    model += (
        fieldwork_cost
        + penalty * total_deviation,
        "Total_Penalized_Cost",
    )

    # --------------------------------------------------------
    # Team capacities
    # --------------------------------------------------------

    for t in teams:

        model += (
            pulp.lpSum(
                x[t][s]
                for s in strata
            )
            <= capacity[t],
            f"Capacity_{t}",
        )

    # --------------------------------------------------------
    # Flexible Neyman allocation
    # --------------------------------------------------------

    for s in strata:

        model += (
            pulp.lpSum(
                x[t][s]
                for t in teams
            )
            ==
            target[s]
            + d_plus[s]
            - d_minus[s],
            f"Neyman_Balance_{s}",
        )

    # --------------------------------------------------------
    # Keep total sample size fixed
    # --------------------------------------------------------

    model += (
        pulp.lpSum(
            x[t][s]
            for t in teams
            for s in strata
        )
        == TOTAL_SAMPLE,
        "Total_Sample_Size",
    )

    # --------------------------------------------------------
    # Prevent extreme departures from Neyman allocation
    # --------------------------------------------------------

    for s in strata:

        lower_bound = max(
            1,
            int(
                np.floor(
                    (1 - MAX_DEVIATION)
                    * target[s]
                )
            ),
        )

        upper_bound = int(
            np.ceil(
                (1 + MAX_DEVIATION)
                * target[s]
            )
        )

        realized = pulp.lpSum(
            x[t][s]
            for t in teams
        )

        model += (
            realized >= lower_bound,
            f"Lower_Bound_{s}",
        )

        model += (
            realized <= upper_bound,
            f"Upper_Bound_{s}",
        )

    # --------------------------------------------------------
    # Solve
    # --------------------------------------------------------

    solver = pulp.PULP_CBC_CMD(msg=False)

    model.solve(solver)

    status = pulp.LpStatus[model.status]

    if status != "Optimal":
        raise RuntimeError(
            f"No optimal solution for lambda={penalty}. "
            f"Solver status: {status}"
        )

    # --------------------------------------------------------
    # Extract solution
    # --------------------------------------------------------

    realized_allocation = {}
    allocation_rows = []
    team_rows = []

    for s in strata:

        realized = int(
            round(
                sum(
                    pulp.value(x[t][s])
                    for t in teams
                )
            )
        )

        realized_allocation[s] = realized

        allocation_rows.append(
            {
                "Lambda": penalty,
                "Stratum": s,
                "Neyman_Target": target[s],
                "Realized_Sample": realized,
                "Deviation": (
                    realized - target[s]
                ),
                "Absolute_Deviation": abs(
                    realized - target[s]
                ),
            }
        )

    # Store team-stratum flows as well.
    for t in teams:

        for s in strata:

            flow = int(
                round(
                    pulp.value(x[t][s])
                )
            )

            team_rows.append(
                {
                    "Lambda": penalty,
                    "Team": t,
                    "Stratum": s,
                    "Allocation": flow,
                    "Unit_Cost": unit_cost[t, s],
                    "Flow_Cost": (
                        flow * unit_cost[t, s]
                    ),
                }
            )

    actual_cost = pulp.value(fieldwork_cost)

    absolute_deviation = sum(
        abs(
            realized_allocation[s]
            - target[s]
        )
        for s in strata
    )

    estimator_variance = stratified_variance(
        realized_allocation,
        stats,
    )

    return {
        "lambda": penalty,
        "cost": actual_cost,
        "deviation": absolute_deviation,
        "variance": estimator_variance,
        "objective": pulp.value(model.objective),
        "allocation": allocation_rows,
        "team_allocation": team_rows,
    }
