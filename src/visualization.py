import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import networkx as nx

from .config import FIGURES_DIR, RESULTS_DIR


NAVY = "#183153"
TEAL = "#168C88"
GOLD = "#E9B44C"
BLUE = "#527BA7"
RED = "#C65D57"
GRID = "#E2E8F0"

STRATA_COLORS = [TEAL, GOLD, BLUE]


def configure_style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 15,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#CBD5E1",
        "axes.labelcolor": NAVY,
        "axes.titlecolor": NAVY,
        "xtick.color": NAVY,
        "ytick.color": NAVY,
        "grid.color": GRID,
        "grid.alpha": 0.8,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "legend.frameon": False,
    })


def save_figure(fig, filename):
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    fig.tight_layout()

    fig.savefig(
        FIGURES_DIR / filename,
        dpi=300,
        bbox_inches="tight",
        facecolor="white",
    )

    plt.close(fig)


def plot_neyman_allocation(targets):
    fig, ax = plt.subplots(figsize=(8, 4.8))

    bars = ax.bar(
        targets["Stratum"],
        targets["Neyman_Sample"],
        color=STRATA_COLORS,
        width=0.58,
    )

    ax.bar_label(bars, padding=5, fontweight="bold")

    ax.set_title("Optimal Neyman Sample Allocation", pad=18)
    ax.set_ylabel("Number of interviews")
    ax.set_ylim(0, targets["Neyman_Sample"].max() * 1.18)
    ax.grid(axis="y")
    ax.set_axisbelow(True)

    save_figure(fig, "01_neyman_allocation.png")


def plot_cost_matrix(costs):
    matrix = costs.pivot(
        index="Team",
        columns="Stratum",
        values="Cost",
    )

    fig, ax = plt.subplots(figsize=(8, 5))

    im = ax.imshow(matrix, cmap="YlGnBu", aspect="auto")

    ax.set_xticks(range(len(matrix.columns)))
    ax.set_xticklabels(matrix.columns)

    ax.set_yticks(range(len(matrix.index)))
    ax.set_yticklabels(matrix.index)

    midpoint = (matrix.min().min() + matrix.max().max()) / 2

    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):

            number = matrix.iloc[i, j]

            ax.text(
                j, i, f"{number:.2f}",
                ha="center",
                va="center",
                color="white" if number > midpoint else NAVY,
                fontweight="bold",
            )

    ax.set_title("Team-Stratum Interview Cost Matrix", pad=18)
    fig.colorbar(im, ax=ax, label="Cost per interview")

    save_figure(fig, "02_cost_matrix.png")


def plot_network_flow(solution, capacities, targets):
    graph = nx.DiGraph()

    teams = capacities["Team"].tolist()
    strata = targets["Stratum"].tolist()

    positions = {"Source": (0, 1.5), "Sink": (3, 1.5)}

    for i, team in enumerate(teams):
        positions[team] = (1, 3 - i)

    for i, stratum in enumerate(strata):
        positions[stratum] = (2, 2.7 - 1.2 * i)

    used = solution.groupby("Team")["Allocation"].sum()

    for team in teams:
        graph.add_edge(
            "Source", team,
            flow=int(used[team])
        )

    for row in solution.itertuples():
        if row.Allocation > 0:
            graph.add_edge(
                row.Team,
                row.Stratum,
                flow=int(row.Allocation),
            )

    for row in targets.itertuples():
        graph.add_edge(
            row.Stratum,
            "Sink",
            flow=int(row.Neyman_Sample),
        )

    fig, ax = plt.subplots(figsize=(13, 7))

    nx.draw_networkx_nodes(
        graph, positions,
        nodelist=teams,
        node_color=NAVY,
        node_size=3200,
        ax=ax,
    )

    nx.draw_networkx_nodes(
        graph, positions,
        nodelist=strata,
        node_color=TEAL,
        node_size=3500,
        ax=ax,
    )

    nx.draw_networkx_nodes(
        graph, positions,
        nodelist=["Source", "Sink"],
        node_color=GOLD,
        node_size=2700,
        ax=ax,
    )

    widths = [
        0.8 + 3.5 * graph[u][v]["flow"] / 185
        for u, v in graph.edges()
    ]

    nx.draw_networkx_edges(
        graph, positions,
        width=widths,
        edge_color=BLUE,
        arrowsize=18,
        node_size=3500,
        alpha=0.8,
        ax=ax,
    )

    labels = {
        node: node.replace("_", " ")
        for node in graph.nodes()
    }

    nx.draw_networkx_labels(
        graph, positions,
        labels={n: labels[n] for n in teams + strata},
        font_color="white",
        font_weight="bold",
        font_size=10,
        ax=ax,
    )

    nx.draw_networkx_labels(
        graph, positions,
        labels={"Source": "Source", "Sink": "Sink"},
        font_color=NAVY,
        font_weight="bold",
        ax=ax,
    )

    nx.draw_networkx_edge_labels(
        graph, positions,
        edge_labels={
            (u, v): graph[u][v]["flow"]
            for u, v in graph.edges()
            if u == "Source" or v == "Sink"
        },
        font_size=10,
        rotate=False,
        ax=ax,
    )

    ax.set_title(
        "Optimal Minimum-Cost Fieldwork Network",
        pad=20,
    )

    for i, row in enumerate(
        solution[solution["Allocation"] > 0].itertuples()
    ):
        start = np.array(positions[row.Team])
        end = np.array(positions[row.Stratum])

        fraction = 0.24 + 0.10 * (i % 3)
        point = start + fraction * (end - start)

        ax.text(
            point[0], point[1],
            str(int(row.Allocation)),
            ha="center",
            va="center",
            fontsize=10,
            bbox={
                "facecolor": "white",
                "edgecolor": "none",
                "alpha": 0.95,
                "pad": 1.5,
            },
        )

    ax.margins(0.18)
    ax.axis("off")

    save_figure(fig, "03_optimal_network_flow.png")


def plot_team_utilization(utilization):
    fig, ax = plt.subplots(figsize=(8, 4.8))

    names = utilization["Team"].str.replace("_", " ")

    ax.barh(
        names,
        utilization["Used"],
        color=TEAL,
        label="Assigned interviews",
    )

    ax.barh(
        names,
        utilization["Unused"],
        left=utilization["Used"],
        color=GRID,
        label="Unused capacity",
    )

    for i, row in enumerate(utilization.itertuples()):
        ax.text(
            row.Used / 2, i,
            f"{row.Used}/{row.Capacity}",
            ha="center", va="center",
            color="white",
            fontweight="bold",
        )

    ax.invert_yaxis()
    ax.set_title("Field Team Capacity Utilization", pad=18)
    ax.set_xlabel("Interview capacity")
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.15),
        ncol=2,
    )

    save_figure(fig, "04_team_utilization.png")


def plot_capacity_sensitivity(results):
    fig, ax = plt.subplots(figsize=(8.5, 5))

    ax.plot(
        results["Capacity_Factor"],
        results["Minimum_Cost"],
        color=TEAL,
        linewidth=2.6,
        marker="o",
        markersize=7,
    )

    for row in results.itertuples():
        ax.annotate(
            f"{row.Minimum_Cost:,.2f}",
            (row.Capacity_Factor, row.Minimum_Cost),
            xytext=(0, 10),
            textcoords="offset points",
            ha="center",
            fontsize=9,
        )

    ax.set_title("Capacity Sensitivity Analysis", pad=18)
    ax.set_xlabel("Team capacity multiplier")
    ax.set_ylabel("Minimum fieldwork cost")
    ax.margins(y=0.18)
    ax.grid(True)

    save_figure(fig, "05_capacity_sensitivity.png")


def plot_lambda_cost(results):
    fig, ax = plt.subplots(figsize=(9, 5))

    ax.step(
        results["Lambda"],
        results["Fieldwork_Cost"],
        where="post",
        color=TEAL,
        linewidth=2.4,
    )

    ax.scatter(
        results["Lambda"],
        results["Fieldwork_Cost"],
        color=TEAL,
        s=14,
    )

    ax.set_title("Fieldwork Cost vs Neyman Penalty", pad=18)
    ax.set_xlabel("Penalty parameter (lambda)")
    ax.set_ylabel("Fieldwork cost")
    ax.grid(True)

    save_figure(fig, "06_lambda_cost.png")


def plot_lambda_deviation(results):
    fig, ax = plt.subplots(figsize=(9, 5))

    ax.step(
        results["Lambda"],
        results["Absolute_Deviation"],
        where="post",
        color=BLUE,
        linewidth=2.5,
    )

    ax.scatter(
        results["Lambda"],
        results["Absolute_Deviation"],
        color=BLUE,
        s=14,
    )

    ax.set_title("Departure from Exact Neyman Allocation", pad=18)
    ax.set_xlabel("Penalty parameter (lambda)")
    ax.set_ylabel("Total absolute sample deviation")
    ax.grid(True)

    save_figure(fig, "07_lambda_deviation.png")


def plot_lambda_variance(results):
    fig, ax = plt.subplots(figsize=(9, 5))

    ax.step(
        results["Lambda"],
        results["Variance_Increase_Percent"],
        where="post",
        color=RED,
        linewidth=2.5,
    )

    ax.scatter(
        results["Lambda"],
        results["Variance_Increase_Percent"],
        color=RED,
        s=14,
    )

    ax.axhline(0, color=NAVY, linestyle="--", alpha=0.6)

    ax.set_title("Statistical Precision Loss vs Penalty", pad=18)
    ax.set_xlabel("Penalty parameter (lambda)")
    ax.set_ylabel("Variance increase (%)")
    ax.grid(True)

    save_figure(fig, "08_lambda_variance.png")


def plot_cost_precision_frontier(results, frontier):
    fig, ax = plt.subplots(figsize=(9, 5.5))

    ax.scatter(
        results["Fieldwork_Cost"],
        results["Variance_Increase_Percent"],
        color=BLUE,
        alpha=0.3,
        s=40,
        label="Tested solutions",
    )

    ax.plot(
        frontier["Fieldwork_Cost"],
        frontier["Variance_Increase_Percent"],
        color=TEAL,
        marker="o",
        markersize=8,
        linewidth=2,
        linestyle="--",
        label="Nondominated tested solutions",
    )

    for row in frontier.itertuples():
        ax.annotate(
            f"{row.Fieldwork_Cost:,.2f}",
            (row.Fieldwork_Cost,
             row.Variance_Increase_Percent),
            xytext=(0, 12),
            textcoords="offset points",
            ha="center",
            fontsize=9,
        )

    ax.set_title("Fieldwork Cost-Statistical Precision Trade-off",
                 pad=18)

    ax.set_xlabel("Fieldwork cost")
    ax.set_ylabel("Variance increase (%)")
    ax.margins(x=0.12, y=0.2)
    ax.legend()
    ax.grid(True)

    save_figure(fig, "09_cost_precision_frontier.png")


def generate_all_figures():
    configure_style()

    def read(filename):
        return pd.read_csv(RESULTS_DIR / filename)

    targets = read("neyman_allocation.csv")
    costs = read("cost_matrix.csv")
    capacities = read("team_capacity.csv")
    solution = read("optimal_allocation.csv")
    utilization = read("team_utilization.csv")
    capacity_results = read("capacity_sensitivity.csv")
    lambda_results = read("lambda_sensitivity.csv")
    frontier = read("cost_precision_frontier.csv")

    plot_neyman_allocation(targets)
    plot_cost_matrix(costs)
    plot_network_flow(solution, capacities, targets)
    plot_team_utilization(utilization)
    plot_capacity_sensitivity(capacity_results)
    plot_lambda_cost(lambda_results)
    plot_lambda_deviation(lambda_results)
    plot_lambda_variance(lambda_results)
    plot_cost_precision_frontier(lambda_results, frontier)

    return sorted(FIGURES_DIR.glob("0[1-9]_*.png"))
