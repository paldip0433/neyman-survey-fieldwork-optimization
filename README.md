# Network Flow Models for Optimal Survey Sampling and Fieldwork Allocation

**IE 501 - Optimization Models | IIT Bombay**

This project combines Neyman allocation from stratified sampling with minimum-cost network flow optimization.

## 1. Introduction

In a survey, we often divide the population into different groups and collect samples from each group. These groups are called strata.

Neyman allocation helps us decide how many samples should be collected from each stratum to reduce the variance of the estimator.

However, in practice, survey teams have limited capacity. The cost of collecting data also differs across regions and field teams.

In this project, we use network flow optimization to assign field teams to different strata while keeping the total fieldwork cost as low as possible.

We also study what happens when we allow small changes in the original Neyman allocation.

## 2. Objectives

- Find the sample size for each stratum using Neyman allocation.
- Assign interviews to field teams at minimum cost.
- Solve the optimization problem using PuLP and Pyomo.
- Study the effect of increasing team capacity.
- Study the effect of allowing deviations from Neyman allocation.
- Compare fieldwork cost and statistical precision.

## 3. Dataset

The project uses a synthetic survey dataset containing 1,000 respondents and 22 variables.

Monthly income is used as the study variable.

| Stratum | Population | Mean income | Standard deviation |
|---|---:|---:|---:|
| Rural | 350 | 26,060.03 | 10,476.91 |
| Semi-Urban | 230 | 43,711.24 | 15,162.81 |
| Urban | 420 | 73,602.14 | 27,342.85 |
| Total | 1,000 | - | - |

The main variables used in this project are:

| Variable | Description |
|---|---|
| Respondent_ID | Unique respondent ID |
| Stratum | Rural, Semi-Urban or Urban |
| Monthly_Income | Monthly income of the respondent |
| Interview_Cost | Cost of conducting an interview |
| GPS_Distance_km | Distance travelled |
| Survey_Time_Min | Time required for an interview |
| Travel_Difficulty | Difficulty of travelling to the respondent |

The dataset is available [here](data/synthetic_survey_dataset.csv).

## 4. Methodology

```mermaid
flowchart TD
    A[Synthetic Survey Dataset] --> B[Stratum Statistics]
    B --> C[Neyman Allocation]
    A --> D[Team-Stratum Cost Matrix]
    C --> E[Minimum-Cost Flow Model]
    D --> E
    E --> F[PuLP - CBC]
    E --> G[Pyomo - HiGHS]
    F --> H[Solver Comparison]
    G --> H
    H --> I[Capacity Sensitivity Analysis]
    H --> J[Flexible Neyman Allocation]
    J --> K[Penalty Sensitivity Analysis]
    K --> L[Cost and Variance Comparison]
```

## 5. Neyman Allocation

Let

- $N_h$ be the population size of stratum $h$.
- $S_h$ be the standard deviation of stratum $h$.
- $n$ be the total sample size.
- $n_h^*$ be the Neyman target for stratum $h$.

The Neyman allocation formula is

$$
n_h^* = n \frac{N_h S_h}{\sum_{j=1}^{L} N_j S_j}
$$

A stratum receives more samples if it has a larger population or a higher standard deviation.

Here, the total sample size is fixed at 300. The largest remainder method is used to convert the sample sizes into integers while keeping their sum equal to 300.

### Sample allocation

| Stratum | Population | Neyman sample |
|---|---:|---:|
| Rural | 350 | 59 |
| Semi-Urban | 230 | 56 |
| Urban | 420 | 185 |
| Total | 1,000 | 300 |

![Neyman allocation](figures/01_neyman_allocation.png)

The Urban stratum receives the largest number of samples because it has both a large population and a high standard deviation in monthly income.

[View allocation results](results/neyman_allocation.csv)

## 6. Fieldwork Cost and Team Capacity

The cost of conducting an interview depends on the stratum and the field team.

We construct a baseline cost for each stratum using interview cost, travel distance, interview time and travel difficulty.

Team-specific factors are then used to obtain the final cost matrix.

### Team-stratum cost matrix

| Team | Rural | Semi-Urban | Urban |
|---|---:|---:|---:|
| Team A | 28.93 | 22.02 | 18.11 |
| Team B | 27.67 | 20.26 | 20.12 |
| Team C | 22.64 | 20.92 | 21.73 |
| Team D | 22.14 | 22.02 | 21.13 |

![Cost matrix](figures/02_cost_matrix.png)

Team A has the lowest interview cost in the Urban stratum, while Team D has the lowest cost in the Rural stratum.

### Team capacities

| Team | Maximum interviews |
|---|---:|
| Team A | 85 |
| Team B | 80 |
| Team C | 75 |
| Team D | 70 |
| Total | 310 |

The total capacity is 310, and we need to conduct 300 interviews.

[Cost matrix](results/cost_matrix.csv) |
[Team capacities](results/team_capacity.csv) |
[Stratum costs](results/stratum_cost_summary.csv)

## 7. Minimum-Cost Network Flow Model

Let

- $x_{kh}$ be the number of interviews assigned to team $k$ in stratum $h$.
- $c_{kh}$ be the cost per interview.
- $C_k$ be the maximum capacity of team $k$.
- $n_h^*$ be the required sample size of stratum $h$.

### Objective function

$$
\min \sum_{k=1}^{K}\sum_{h=1}^{L} c_{kh}x_{kh}
$$

### Constraints

Each stratum must receive its required number of interviews.

$$
\sum_{k=1}^{K}x_{kh}=n_h^*
\qquad \forall h
$$

The number of interviews assigned to a team cannot exceed its capacity.

$$
\sum_{h=1}^{L}x_{kh}\leq C_k
\qquad \forall k
$$

The number of interviews must be a non-negative integer.

$$
x_{kh}\in\mathbb{Z}_{\geq 0}
$$

This problem can be represented as a minimum-cost flow network.

```text
Source --> Field Teams --> Strata --> Sink
```

The flow on an edge represents the number of interviews assigned.

## 8. Optimal Fieldwork Allocation

The following allocation was obtained after solving the optimization problem.

| Team | Rural | Semi-Urban | Urban | Total |
|---|---:|---:|---:|---:|
| Team A | 0 | 0 | 85 | 85 |
| Team B | 0 | 0 | 80 | 80 |
| Team C | 9 | 56 | 0 | 65 |
| Team D | 50 | 0 | 20 | 70 |
| Total | 59 | 56 | 185 | 300 |

**Minimum fieldwork cost: 6,053.83**

![Optimal network flow](figures/03_optimal_network_flow.png)

All three Neyman targets are satisfied, and none of the teams exceeds its capacity.

### Team utilization

| Team | Used capacity | Available capacity | Utilization |
|---|---:|---:|---:|
| Team A | 85 | 85 | 100% |
| Team B | 80 | 80 | 100% |
| Team C | 65 | 75 | 86.67% |
| Team D | 70 | 70 | 100% |
| Total | 300 | 310 | 96.77% |

![Team utilization](figures/04_team_utilization.png)

Teams A, B and D are fully utilized. Team C has an unused capacity of 10 interviews.

[Optimal allocation](results/optimal_allocation.csv) |
[Team utilization](results/team_utilization.csv)

## 9. Solver Comparison

The same optimization problem was solved using two different implementations.

| Implementation | Solver | Status | Minimum cost |
|---|---|---|---:|
| PuLP | CBC | Optimal | 6,053.83 |
| Pyomo | HiGHS | Optimal | 6,053.83 |

Both solvers returned the same optimal cost and the same team allocation in this experiment.

The difference between their objective values is zero.

[Solver comparison](results/solver_comparison.csv) |
[Pyomo allocation](results/pyomo_allocation.csv)

## 10. Capacity Sensitivity Analysis

In this experiment, we increase the capacity of the field teams and solve the optimization problem again.

The Neyman sample sizes are kept unchanged.

| Capacity factor | Total capacity | Minimum cost | Cost saving |
|---:|---:|---:|---:|
| 1.00 | 310 | 6,053.83 | 0.00 |
| 1.05 | 324 | 6,033.21 | 20.62 |
| 1.10 | 340 | 6,017.09 | 36.74 |
| 1.15 | 355 | 6,002.37 | 51.46 |
| 1.20 | 372 | 5,986.38 | 67.45 |
| 1.30 | 402 | 5,959.74 | 94.09 |

![Capacity sensitivity](figures/05_capacity_sensitivity.png)

As the capacity increases, the minimum fieldwork cost decreases. This happens because the model can assign more interviews to teams with lower interview costs.

At a capacity factor of 1.30, the fieldwork cost decreases by about 1.55%.

However, increasing capacity also increases the amount of unused capacity. The cost of providing this additional capacity is not included in the model.

[Complete capacity sensitivity results](results/capacity_sensitivity.csv)

## 11. Flexible Neyman Allocation

So far, we have required the sample sizes to match the Neyman targets exactly.

We now allow the sample sizes to move away from these targets within a specified limit.

Let $d_h^+$ and $d_h^-$ denote the positive and negative deviations from the Neyman target.

The new allocation constraint is

$$
\sum_{k=1}^{K}x_{kh}
$$
$$
= n_h^*+d_h^+-d_h^-
$$

The objective function becomes

$$
\min
\left[
\sum_{k=1}^{K}\sum_{h=1}^{L}c_{kh}x_{kh}
+
\lambda\sum_{h=1}^{L}(d_h^++d_h^-)
\right]
$$

where

$$
d_h^+,d_h^-\geq 0
$$

The total number of interviews remains fixed.

$$
\sum_{k=1}^{K}\sum_{h=1}^{L}x_{kh}=300
$$

The team capacity constraints remain unchanged. The model uses a maximum deviation setting of 25% from the Neyman targets.

The penalty parameter $\lambda$ controls how much importance is given to staying close to the original allocation.

- A small value of $\lambda$ gives more importance to reducing fieldwork cost.
- A large value of $\lambda$ gives more importance to matching the Neyman targets.

## 12. Penalty Sensitivity Analysis

We tested 41 values of $\lambda$ from 0 to 2 with a step size of 0.05.

### Fieldwork cost

![Fieldwork cost vs penalty](figures/06_lambda_cost.png)

As the penalty increases, the fieldwork cost increases because the model moves closer to the original Neyman allocation.

### Deviation from Neyman allocation

The total absolute deviation is calculated as

$$
D=\sum_{h=1}^{L}|n_h-n_h^*|
$$

![Deviation from Neyman allocation](figures/07_lambda_deviation.png)

The deviation decreases as the penalty increases.

The first tested value of $\lambda$ at which the exact Neyman allocation is obtained is 0.90.

### Sample allocation for different penalties

| Tested penalty range | Rural | Semi-Urban | Urban | Total deviation |
|---|---:|---:|---:|---:|
| 0.00 - 0.50 | 44 | 70 | 186 | 30 |
| 0.55 - 0.60 | 45 | 70 | 185 | 28 |
| 0.65 - 0.85 | 50 | 65 | 185 | 18 |
| 0.90 - 2.00 | 59 | 56 | 185 | 0 |

The graphs have a step-like shape because the number of interviews is an integer and the same allocation can remain optimal for several penalty values.

[Penalty sensitivity results](results/lambda_sensitivity.csv) |
[Stratum allocations](results/lambda_stratum_allocations.csv) |
[Team allocations](results/lambda_team_allocations.csv)

## 13. Statistical Precision

We use the variance of the stratified sample mean to compare the statistical precision of different allocations.

The stratified mean estimator is

$$
\bar{Y}_{st}=\sum_{h=1}^{L}W_h\bar{Y}_h
$$

where

$$
W_h=\frac{N_h}{N}
$$

Under simple random sampling without replacement within each stratum, the variance is

$$
\operatorname{Var}(\bar{Y}_{st})
$$

$$
\sum_{h=1}^{L}
W_h^2
\left(1-\frac{n_h}{N_h}\right)
\frac{S_h^2}{n_h}
$$

The variance under the exact Neyman allocation is used as the benchmark.

$$
V_{\text{Neyman}}=752660.9363
$$

The percentage increase in variance is calculated as

$$
\text{Variance increase}
$$

$$
\frac{V-V_{\text{Neyman}}}
{V_{\text{Neyman}}}
\times100
$$

![Variance increase vs penalty](figures/08_lambda_variance.png)

In this experiment, the variance decreases as the penalty increases and the allocation moves closer to the Neyman targets.

## 14. Cost and Statistical Precision

The main results of the flexible model are given below.

| Penalty | Allocation (R, S, U) | Fieldwork cost | Variance increase |
|---:|---|---:|---:|
| 0.00 | (44, 70, 186) | 6,031.24 | 4.0423% |
| 0.55 | (45, 70, 185) | 6,032.25 | 3.6493% |
| 0.65 | (50, 65, 185) | 6,038.35 | 1.4550% |
| 0.90 | (59, 56, 185) | 6,053.83 | 0.0000% |

![Cost and precision trade-off](figures/09_cost_precision_frontier.png)

The four points shown in the graph are the distinct nondominated solutions obtained from the tested penalty values.

A solution is called nondominated if no other tested solution has both a lower or equal cost and a lower or equal variance, with at least one of them being strictly lower.

The dashed lines are only used to connect the observed points. They do not represent additional feasible allocations.

Some observations from the experiment:

- At $\lambda=0$, we save 22.59 cost units, but the variance increases by about 4.04%.
- At $\lambda=0.65$, we save 15.48 cost units with a variance increase of about 1.46%.
- At $\lambda=0.90$, the exact Neyman allocation is obtained.

The cost savings are small in this dataset. Therefore, the choice between these allocations depends on how much increase in variance we are willing to accept.

[Cost-precision results](results/cost_precision_frontier.csv)

## 15. Repository Structure

```text
neyman-survey-fieldwork-optimization/
|
|-- data/
|   `-- synthetic_survey_dataset.csv
|
|-- docs/
|   `-- project_presentation.pptx
|
|-- notebooks/
|   `-- neyman_fieldwork_allocation.ipynb
|
|-- src/
|   |-- __init__.py
|   |-- config.py
|   |-- data_processing.py
|   |-- neyman_allocation.py
|   |-- cost_matrix.py
|   |-- statistical_precision.py
|   |-- pulp_optimizer.py
|   |-- pyomo_optimizer.py
|   |-- flexible_allocation.py
|   |-- sensitivity_analysis.py
|   `-- visualization.py
|
|-- tests/
|   |-- test_neyman_allocation.py
|   |-- test_optimization.py
|   `-- test_sensitivity.py
|
|-- results/
|-- figures/
|-- main.py
|-- requirements.txt
|-- README.md
`-- .gitignore
```

The `results/` folder contains 15 CSV files, and the `figures/` folder contains nine plots generated by the Python code.

## 16. How to Run the Project

### Clone the repository

```bash
git clone https://github.com/paldip0433/neyman-survey-fieldwork-optimization.git

cd neyman-survey-fieldwork-optimization
```

### Install the required libraries

```bash
pip install -r requirements.txt
```

### Run the complete project

```bash
python main.py
```

This runs the statistical analysis, both optimization models, the sensitivity experiments and the visualization code.

All results and figures are saved in their respective folders.

### Run the tests

```bash
python -m pytest tests -v
```

The project was tested using Python 3.13.18 in Google Colab.

PuLP version 3.0.2 was used for compatibility with the CBC implementation.

### Notebook and presentation

The original academic work is also included:

- [Jupyter notebook](notebooks/neyman_fieldwork_allocation.ipynb)
- [Course project presentation](docs/project_presentation.pptx)

The main Python script is the recommended way to reproduce the current results.

## 17. Testing

A total of 21 automated tests were written using pytest.

| Test category | Tests | Result |
|---|---:|---|
| Dataset and Neyman allocation | 5 | Passed |
| Optimization and feasibility | 6 | Passed |
| Sensitivity analysis | 10 | Passed |
| Total | 21 | Passed |

The tests check the sample sizes, estimator variance, team capacity constraints, solver agreement and sensitivity analysis results.

All 21 tests passed in the Google Colab environment.

## 18. Libraries Used

| Library | Purpose |
|---|---|
| NumPy | Numerical calculations |
| Pandas | Data processing |
| PuLP | Integer linear programming |
| Pyomo | Optimization modelling |
| CBC | Optimization solver |
| HiGHS | Optimization solver |
| NetworkX | Network representation |
| Matplotlib | Plotting |
| Pytest | Automated testing |

## 19. Limitations

- The dataset is synthetic.
- The team capacities and team-specific cost factors are assumed.
- Individual respondent locations and travel routes are not optimized.
- The cost of increasing team capacity is not included.
- The flexible model penalizes deviations from Neyman allocation rather than directly minimizing variance.
- The penalty experiment uses a finite grid, so it does not necessarily find every possible cost-variance trade-off.
- The variance calculation assumes simple random sampling without replacement within each stratum.

## 20. Future Work

The model can be extended by using real survey data, adding travel routes, considering interviewer schedules and including uncertainty in travel costs and team availability.

Another possible extension is to optimize fieldwork cost and estimator variance directly as two separate objectives.

## 21. Conclusion

This project shows how Neyman allocation and network flow optimization can be used together in survey planning.

Neyman allocation decides how many samples should be collected from each stratum, while the optimization model decides which teams should collect those samples.

For the given dataset, both PuLP and Pyomo give a minimum fieldwork cost of 6,053.83 while satisfying the exact Neyman targets.

The flexible model shows that a small reduction in fieldwork cost is possible if we allow some increase in estimator variance.

## References

- Cochran, W. G. (1977). *Sampling Techniques*, 3rd Edition. Wiley.
- Ahuja, R. K., Magnanti, T. L., and Orlin, J. B. (1993). *Network Flows: Theory, Algorithms, and Applications*. Prentice Hall.
- [PuLP Documentation](https://coin-or.github.io/pulp/)
- [Pyomo Documentation](https://pyomo.readthedocs.io/)
- [HiGHS Documentation](https://highs.dev/)

## Author

**Dipendu Pal**

IE 501 - Optimization Models  
Department of Industrial Engineering and Operations Research  
Indian Institute of Technology Bombay
