import pandas as pd
import numpy as np


# Data types for match data columns
MATCH_DTYPES = {
    "Div": "category", "Date": "string", "Time": "string",
    "HomeTeam": "string", "AwayTeam": "string",
    "FTHG": "Int64", "FTAG": "Int64", "HTHG": "Int64", "HTAG": "Int64",
    "FTR": "category", "HTR": "category",
    "HS": "Int64", "AS": "Int64", "HST": "Int64", "AST": "Int64",
    "HF": "Int64", "AF": "Int64", "HC": "Int64", "AC": "Int64",
    "HY": "Int64", "AY": "Int64", "HR": "Int64", "AR": "Int64",
    "AvgH": "Float64", "AvgD": "Float64", "AvgA": "Float64",
    "Avg>2.5": "Float64", "Avg<2.5": "Float64",
}


# Column names to keep for match data
MATCH_COLUMNS = [
    "div", "season", "date", "time", "home_team", "away_team",
    "fthg", "ftag", "hthg", "htag", "ftr", "htr",
    "home_shots", "away_shots", "hst", "ast", "hf", "af", "hc", "ac", "hy", "ay", "hr", "ar",
    "avgh", "avgd", "avga", "avg_over25", "avg_under25"
]


# Column renaming map for match and fixture data
RENAME_MAP = {
    "HomeTeam": "home_team",
    "AwayTeam": "away_team",
    "HS": "home_shots",
    "AS": "away_shots",
    "Avg>2.5": "avg_over25",
    "Avg<2.5": "avg_under25"
}


# Function to load and combine multiple CSV files into a single DataFrame
def load_and_combine_csvs(csv_files: list) -> pd.DataFrame:
    frames = []
    
    # Mapping of legacy column names to new standardized names
    legacy_mapping = {
        'BbAvH': 'AvgH',
        'BbAvD': 'AvgD',
        'BbAvA': 'AvgA',
        'BbAv>2.5': 'Avg>2.5',
        'BbAv<2.5': 'Avg<2.5',
    }

    for fp in csv_files:
        try:
            df = pd.read_csv(fp, low_memory=False, encoding='latin1')
            df.columns = [str(c).replace('ï»¿', '').replace('\ufeff', '').strip() for c in df.columns]
            df = df.rename(columns=legacy_mapping)
            
            # If 'Div' column is missing or all values are NaN, set it to the filename
            if 'Div' not in df.columns or df['Div'].isna().all():
                df['Div'] = os.path.basename(fp).replace('.csv', '')
            
            # Ensure all required columns are present, adding missing ones with NA values
            for col, d_type in MATCH_DTYPES.items():
                if col not in df.columns:
                    df[col] = pd.Series(pd.NA, index=df.index, dtype=d_type)
                    
            # Filter the DataFrame to keep only the columns defined in MATCH_DTYPES
            df = df[list(MATCH_DTYPES.keys())]
            
            # Convert columns to their specified data types
            for col, d_type in MATCH_DTYPES.items():
                try:
                    df[col] = df[col].astype(d_type)
                except (ValueError, TypeError):
                    pass
            
            frames.append(df)
            
        except Exception as e:
            print(f"Error processing {fp}: {e}")

    if not frames:
        raise ValueError("No valid files were processed.")

    combined_df = pd.concat(frames, ignore_index=True)

    return combined_df


def _parse_datetime_and_season(df):
    # Rename columns and convert to lowercase
    df = df.rename(columns=RENAME_MAP, errors="ignore")
    df.columns = df.columns.str.lower()

    # Parse date and time columns, handling errors and missing values
    date_dt = pd.to_datetime(df["date"], dayfirst=True, format="mixed", errors="coerce")
    if (bad := date_dt.isna().sum()):
        print(f"Warning: {bad} rows have unparseable dates (set to NaT)")

    time_series = df["time"].fillna("15:00").astype(str)
    time_parsed = pd.to_datetime(time_series, format="%H:%M", errors="coerce")
    df["time"] = time_parsed.dt.time

    # Calculate the season based on the date, with the season starting in July
    month = date_dt.dt.month
    year = date_dt.dt.year
    year_str = year.astype(str)
    next_year_str = (year + 1).astype(str)
    prev_year_str = (year - 1).astype(str)
    season = np.where(
        month >= 7,
        year_str + "/" + next_year_str,
        prev_year_str + "/" + year_str,
    )
    season = np.where(date_dt.notna(), season, None)

    # Ensure the 'season' column is present and filled with the determined season values
    if "season" not in df.columns or df["season"].isna().all():
        df["season"] = season

    # Ensure the 'date' column is present and filled with the parsed date values
    df["date"] = date_dt.dt.date

    return df


# Function to clean and standardize match data
def clean_match_data(df):
    df = _parse_datetime_and_season(df)

    # Ensure all required columns are present, adding missing ones with NaN values
    for col in MATCH_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan
    df = df[MATCH_COLUMNS]

    return df


# Column names to keep for fixture data
FIXTURE_COLUMNS = [
    "div", "season", "date", "time", "home_team", "away_team",
    "avgh", "avgd", "avga"
]


# Function to clean and standardize fixture data
def clean_fixture_data(df):
    df = _parse_datetime_and_season(df)

    # # Clean and standardize numeric columns for average odds
    for col in ["avgh", "avgd", "avga"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
            if (bad := df[col].isna().sum()):
                print(f"Warning: {bad} rows have unparseable numeric values in column '{col}' (set to NaN)")

    # Ensure all required columns are present, adding missing ones with NaN values
    for col in FIXTURE_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan
    df = df[FIXTURE_COLUMNS]

    # Drop rows with missing critical information
    df = df.dropna(subset=["home_team", "away_team", "date"])

    return df
