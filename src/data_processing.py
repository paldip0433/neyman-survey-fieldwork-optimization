import pandas as pd

from .config import DATA_PATH


REQUIRED_COLUMNS = {
    "Respondent_ID",
    "Stratum",
    "Monthly_Income",
    "Interview_Cost",
    "GPS_Distance_km",
    "Survey_Time_Min",
    "Travel_Difficulty",
}


def load_data(path=DATA_PATH):
    df = pd.read_csv(path)
    validate_data(df)
    return df


def validate_data(df):
    missing = REQUIRED_COLUMNS.difference(df.columns)

    if missing:
        raise ValueError(
            f"Missing columns: {sorted(missing)}"
        )

    if df[list(REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError("Missing values in required columns.")

    if df["Respondent_ID"].duplicated().any():
        raise ValueError("Duplicate respondent IDs.")

    if df.groupby("Stratum").size().min() < 2:
        raise ValueError("Each stratum needs at least two observations.")

    return True


def summarize_strata(df):
    return (
        df.groupby("Stratum")
        .agg(
            Population=("Respondent_ID", "count"),
            Mean_Income=("Monthly_Income", "mean"),
            Std_Income=("Monthly_Income", "std"),
        )
        .reset_index()
    )
