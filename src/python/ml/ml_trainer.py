import sys
import numpy as np
import pandas as pd
from pathlib import Path
from lightgbm import LGBMClassifier, LGBMRegressor, early_stopping
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import (
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier, XGBRegressor

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from src.python.ml.ensemble import CustomSoftVotingClassifier, CustomVotingRegressor


# Prepare the data for training and testing
def prepare_data(csv_path: str = "data/final_ml_dataset.csv") -> tuple:
    # Load the dataset
    df = pd.read_csv(csv_path)

    # Convert the 'date' column to datetime and sort the DataFrame by date
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    # Drop rows with any missing values
    df = df.dropna()

    # Prepare features (X) and targets (Y)
    #drop_cols = ["match_id", "date", "div"] + [c for c in df.columns if c.startswith("target_")]
    #X = df.drop(columns=drop_cols)
    
    # Select only the features you want to keep for training
    selected_features = [
        "home_avg_cards", 
        "away_avg_draw", 
        "home_defense_strength", 
        "home_attack_strength", 
        "home_avg_draw", 
        "home_avg_btts", 
        "home_avg_goals_conceded", 
        "home_avg_goals_scored", 
        "away_avg_goals_conceded", 
        "home_avg_win", 
        "away_avg_goals_scored", 
        "away_avg_win", 
        "away_avg_btts", 
        "home_rest_days", 
        "home_points", 
        "away_rest_days", 
        "away_avg_cards", 
        "away_avg_loss", 
        "away_defense_strength", 
        "rest_days_margin", 
        "home_avg_loss", 
        "away_avg_corners", 
        "home_avg_fouls", 
        "away_points", 
        "away_avg_shots", 
        "home_avg_shots_target", 
        "away_avg_fouls", 
        "home_avg_shots", 
        "home_avg_corners", 
        "league_h_avg", 
        "league_a_avg", 
        "away_attack_strength",  
        "away_avg_shots_target", 
        "points_delta", 
        "avgd", 
        "avgh", 
        "avga"
        "avg_over25", 
        "avg_under25",
    ]

    X = df[selected_features]
    
    # Prepare target variables
    Y_dict = {}
    for col in df.columns:
        if col.startswith("target_"):
            Y_dict[col[len("target_"):]] = df[col]

    # Split the data into training and testing sets, splitting by date
    initial_split_idx = int(len(df) * 0.8)
    split_date = df["date"].iloc[initial_split_idx]
    split_idx = len(df[df["date"] <= split_date])

    # Ensure that the split index is valid
    X_train = X.iloc[:split_idx]
    X_test = X.iloc[split_idx:]

    # Check that the training and test sets do not share dates
    if df["date"].iloc[:split_idx].max() >= df["date"].iloc[split_idx:].min():
        raise RuntimeError("Data leakage: training and test sets share dates")

    # Split the target variables accordingly
    Y_train_dict = {k: v.iloc[:split_idx] for k, v in Y_dict.items()}
    Y_test_dict = {k: v.iloc[split_idx:] for k, v in Y_dict.items()}

    return X_train, X_test, Y_train_dict, Y_test_dict, df, split_idx


# Define the set of discrete target names
_DISCRETE_TARGETS = {"ftr", "htr", "ht_ft", "btts"}
# Shared base hyperparameters for XGBoost, LightGBM, and RandomForest
_XGB_BASE = dict(
    n_estimators=500, max_depth=7, learning_rate=0.05, random_state=42,
    early_stopping_rounds=20, n_jobs=-1, tree_method="hist",
)
_LGBM_BASE = dict(
    n_estimators=400, max_depth=5, learning_rate=0.05,
    random_state=42, verbose=-1, n_jobs=-1, deterministic=True,
)
_RF_BASE = dict(
    n_estimators=300, max_depth=7, random_state=42, n_jobs=-1,
)


# Train classifiers for discrete target variables
def train_classifiers(X_train, Y_train_dict):
    models = {}

    # Train a classifier for each discrete target variable
    for target_name, y_series in Y_train_dict.items():
        if target_name not in _DISCRETE_TARGETS:
            continue

        # Encode the target variable
        le = LabelEncoder()
        y_encoded = le.fit_transform(y_series.astype(str))
        n_classes = len(le.classes_)

        # Split the data into training, early stopping, and calibration sets
        split_es  = int(len(X_train) * 0.70)
        split_cal = int(len(X_train) * 0.85)

        X_t   = X_train.iloc[:split_es]
        X_es  = X_train.iloc[split_es:split_cal]
        X_cal = X_train.iloc[split_cal:]

        # Split the encoded target variable accordingly
        y_t   = y_encoded[:split_es]
        y_es  = y_encoded[split_es:split_cal]
        y_cal = y_encoded[split_cal:]

        # Adjust scale_pos_weight for binary classification to handle class imbalance
        xgb_kwargs = dict(_XGB_BASE)
        if n_classes == 2:
            neg, pos = np.bincount(y_t)
            xgb_kwargs["scale_pos_weight"] = float(neg) / float(pos)

        # Initialize the models
        xgb_model = XGBClassifier(**xgb_kwargs)
        lgbm_model = LGBMClassifier(**_LGBM_BASE)
        rf_model = RandomForestClassifier(**_RF_BASE, class_weight="balanced")

        # Fit the models
        xgb_model.fit(
            X_t, y_t,
            eval_set=[(X_es, y_es)],
            verbose=False,
        )
        lgbm_model.fit(
            X_t, y_t,
            eval_set=[(X_es, y_es)],
            callbacks=[early_stopping(stopping_rounds=20, verbose=False)],
        )
        rf_model.fit(X_t, y_t)

        # Combine the models into a custom soft voting classifier
        custom_ensemble = CustomSoftVotingClassifier(
            [xgb_model, lgbm_model, rf_model]
        )
        custom_ensemble.fit(X_t, y_t)

        # Calibrate the ensemble
        calibrated = CalibratedClassifierCV(
            estimator=custom_ensemble, 
            method='isotonic',
            cv='prefit'
        )

        calibrated.fit(X_cal, y_cal)

        print(f"  [{target_name}] trained | train: {len(y_t)} | early_stop: {len(y_es)} | calib: {len(y_cal)}")

        models[target_name] = {"model": calibrated, "encoder": le}
    return models


# Train regressors for continuous target variables
def train_regressors(X_train, Y_train_dict):
    models = {}

    # Train a regressor for each continuous target variable
    for target_name, y_series in Y_train_dict.items():
        if target_name in _DISCRETE_TARGETS:
            continue

        # Check if the target variable is numeric
        y_vals = y_series.values
        if not np.issubdtype(y_vals.dtype, np.number):
            continue

        # Split the data into training and early stopping sets
        split_es  = int(len(X_train) * 0.70)

        X_t   = X_train.iloc[:split_es]
        X_es  = X_train.iloc[split_es:]

        y_t   = y_vals[:split_es]
        y_es  = y_vals[split_es:]

        # Initialize and train the regressor
        xgb_model = TransformedTargetRegressor(
            regressor=XGBRegressor(**_XGB_BASE),
            func=np.log1p, inverse_func=np.expm1,
        )
        lgbm_model = TransformedTargetRegressor(
            regressor=LGBMRegressor(**_LGBM_BASE),
            func=np.log1p, inverse_func=np.expm1,
        )
        rf_model = TransformedTargetRegressor(
            regressor=RandomForestRegressor(**_RF_BASE),
            func=np.log1p, inverse_func=np.expm1,
        )
        
        y_es_trans = np.log1p(y_es)
        
        # Fit the models
        xgb_model.fit(
            X_t, y_t,
            eval_set=[(X_es, y_es_trans)],
            verbose=False,
        )
        lgbm_model.fit(
            X_t, y_t,
            eval_set=[(X_es, y_es_trans)],
            callbacks=[early_stopping(stopping_rounds=20, verbose=False)],
        )
        rf_model.fit(X_t, y_t)

        # Combine the models into a custom voting regressor
        voting_reg = CustomVotingRegressor(
            [xgb_model, lgbm_model, rf_model]
        )

        print(f"  [{target_name}] trained | train: {len(y_t)} | early_stop: {len(y_es)}")

        models[target_name] = voting_reg
    return models



