import pandas as pd
import numpy as np


MATCH_COLUMNS = [
    "div", "season", "date", "time", "home_team", "away_team",
    "fthg", "ftag", "hthg", "htag", "ftr", "htr",
    "hs", "as_shots", "hst", "ast", "hf", "af", "hc", "ac", "hy", "ay", "hr", "ar",
    "avgh", "avgd", "avga", "avg_over25", "avg_under25"
]

RENAME_MAP = {
    "HomeTeam": "home_team",
    "AwayTeam": "away_team",
    "AS": "as_shots",
    "Avg>2.5": "avg_over25",
    "Avg<2.5": "avg_under25"
}


def load_and_combine_csvs(file_paths):
    dfs = []
    for fp in file_paths:
        dfs.append(pd.read_csv(fp))
    return pd.concat(dfs, ignore_index=True)


def clean_match_data(df):
    df = df.rename(columns=RENAME_MAP, errors="ignore")
    df.columns = df.columns.str.lower()

    for col in MATCH_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan
    df = df[MATCH_COLUMNS]

    date_dt = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")

    time_series = df["time"].fillna("15:00").astype(str)
    time_parsed = pd.to_datetime(time_series, format="%H:%M", errors="coerce")
    df["time"] = time_parsed.dt.time

    month = date_dt.dt.month
    year = date_dt.dt.year
    season = np.where(
        month >= 7,
        year.astype(str) + "/" + (year + 1).astype(str),
        (year - 1).astype(str) + "/" + year.astype(str),
    )
    season = np.where(date_dt.notna(), season, None)
    df["season"] = season

    df["date"] = date_dt.dt.date

    df = df.replace({np.nan: None})

    return df


FIXTURE_COLUMNS = [
    "div", "season", "date", "time", "home_team", "away_team",
    "avgh", "avgd", "avga"
]


def clean_fixture_data(df):
    df = df.rename(columns=RENAME_MAP, errors="ignore")
    df.columns = df.columns.str.lower()

    date_dt = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")

    time_series = df["time"].fillna("15:00").astype(str)
    time_parsed = pd.to_datetime(time_series, format="%H:%M", errors="coerce")
    df["time"] = time_parsed.dt.time

    month = date_dt.dt.month
    year = date_dt.dt.year
    season = np.where(
        month >= 7,
        year.astype(str) + "/" + (year + 1).astype(str),
        (year - 1).astype(str) + "/" + year.astype(str),
    )
    season = np.where(date_dt.notna(), season, None)
    df["season"] = season

    df["date"] = date_dt.dt.date

    for col in ["avgh", "avgd", "avga"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    for col in FIXTURE_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan
    df = df[FIXTURE_COLUMNS]

    df = df.dropna(subset=["home_team", "away_team", "date"])

    df = df.replace({np.nan: None})

    return df
