from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"
FIGURES_DIR = PROJECT_ROOT / "figures"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
DOCS_DIR = PROJECT_ROOT / "docs"

DATA_PATH = DATA_DIR / "synthetic_survey_dataset.csv"

TOTAL_SAMPLE = 300
MAX_DEVIATION = 0.25

TEAM_CAPACITY = {
    "Team_A": 85,
    "Team_B": 80,
    "Team_C": 75,
    "Team_D": 70,
}

TEAM_FACTOR = {
    "Team_A": {
        "Urban": 0.90,
        "Semi-Urban": 1.00,
        "Rural": 1.15,
    },
    "Team_B": {
        "Urban": 1.00,
        "Semi-Urban": 0.92,
        "Rural": 1.10,
    },
    "Team_C": {
        "Urban": 1.08,
        "Semi-Urban": 0.95,
        "Rural": 0.90,
    },
    "Team_D": {
        "Urban": 1.05,
        "Semi-Urban": 1.00,
        "Rural": 0.88,
    },
}

def ensure_directories():
    for directory in [RESULTS_DIR, FIGURES_DIR]:
        directory.mkdir(parents=True, exist_ok=True)
