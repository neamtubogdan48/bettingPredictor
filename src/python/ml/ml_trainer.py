import json
import os
from datetime import datetime

import joblib
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import warnings
from lightgbm import LGBMClassifier, LGBMRegressor, early_stopping
from sklearn.calibration import CalibratedClassifierCV, CalibrationDisplay
from sklearn.ensemble import (
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.metrics import (
    brier_score_loss,
    confusion_matrix,
    mean_absolute_error,
)
from sklearn.preprocessing import LabelEncoder, label_binarize
from sklearn.frozen import FrozenEstimator
from xgboost import XGBClassifier, XGBRegressor

from sklearn.exceptions import ConvergenceWarning
warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=ConvergenceWarning)

matplotlib.use("Agg")


def prepare_data(csv_path: str = "data/final_ml_dataset.csv") -> tuple:
    df = pd.read_csv(csv_path)

    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    df = df.dropna()

    drop_cols = ["match_id", "date", "div"] + [c for c in df.columns if c.startswith("target_")]
    X = df.drop(columns=drop_cols)

    Y_dict = {}
    for col in df.columns:
        if col.startswith("target_"):
            Y_dict[col[len("target_"):]] = df[col]

    split_idx = int(len(df) * 0.8)

    X_train = X.iloc[:split_idx]
    X_test = X.iloc[split_idx:]

    Y_train_dict = {k: v.iloc[:split_idx] for k, v in Y_dict.items()}
    Y_test_dict = {k: v.iloc[split_idx:] for k, v in Y_dict.items()}

    return X_train, X_test, Y_train_dict, Y_test_dict


_DISCRETE_TARGETS = {"ftr", "htr", "ht_ft", "btts"}


class CustomSoftVotingClassifier:
    _estimator_type = "classifier"
    
    def __init__(self, models):
        self.models = models
        self.classes_ = models[0].classes_

    def predict_proba(self, X):
        probas = [m.predict_proba(X) for m in self.models]
        return np.mean(probas, axis=0)
    
    def fit(self, X, y=None):
        return self
    
    def predict(self, X):
        probas = self.predict_proba(X)
        return self.classes_[np.argmax(probas, axis=1)]


class CustomVotingRegressor:
    _estimator_type = "regressor"
    
    def __init__(self, models):
        self.models = models

    def predict(self, X):
        preds = [m.predict(X) for m in self.models]
        return np.mean(preds, axis=0)
    
    def fit(self, X, y=None):
        return self
    

def train_classifiers(X_train, Y_train_dict):
    models = {}

    for target_name, y_series in Y_train_dict.items():
        if target_name not in _DISCRETE_TARGETS:
            continue

        le = LabelEncoder()
        y_encoded = le.fit_transform(y_series.astype(str))

        split_es  = int(len(X_train) * 0.70)
        split_cal = int(len(X_train) * 0.85)

        X_t   = X_train.iloc[:split_es]
        X_es  = X_train.iloc[split_es:split_cal]
        X_cal = X_train.iloc[split_cal:]

        y_t   = y_encoded[:split_es]
        y_es  = y_encoded[split_es:split_cal]
        y_cal = y_encoded[split_cal:]

        xgb_model = XGBClassifier(
            n_estimators=500, max_depth=7, learning_rate=0.05, random_state=42,
            early_stopping_rounds=20, n_jobs=-1, tree_method='hist'
        )
        lgbm_model = LGBMClassifier(
            n_estimators=400, max_depth=5, learning_rate=0.05,
            random_state=42, verbose=-1, n_jobs=-1
        )
        rf_model = RandomForestClassifier(
            n_estimators=300, max_depth=7, random_state=42, n_jobs=-1
        )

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

        custom_ensemble = CustomSoftVotingClassifier(
            [xgb_model, lgbm_model, rf_model]
        )
        calibrated = CalibratedClassifierCV(
            estimator=FrozenEstimator(custom_ensemble), method='sigmoid',
        )
        calibrated.fit(X_cal, y_cal)

        print(f"  [{target_name}] trained | train: {len(y_t)} | early_stop: {len(y_es)} | calib: {len(y_cal)}")

        models[target_name] = {"model": calibrated, "encoder": le}
    return models


def train_regressors(X_train, Y_train_dict):
    models = {}

    for target_name, y_series in Y_train_dict.items():
        if target_name in _DISCRETE_TARGETS:
            continue

        y_vals = y_series.values
        if not np.issubdtype(y_vals.dtype, np.number):
            continue

        split_es  = int(len(X_train) * 0.70)
        split_val = int(len(X_train) * 0.85)

        X_t   = X_train.iloc[:split_es]
        X_es  = X_train.iloc[split_es:split_val]
        X_val = X_train.iloc[split_val:]

        y_t   = y_vals[:split_es]
        y_es  = y_vals[split_es:split_val]

        xgb_model = XGBRegressor(
            n_estimators=500, max_depth=7, learning_rate=0.05, random_state=42,
            early_stopping_rounds=20, n_jobs=-1, tree_method='hist'
        )
        lgbm_model = LGBMRegressor(
            n_estimators=400, max_depth=5, learning_rate=0.05,
            random_state=42, verbose=-1, n_jobs=-1
        )
        rf_model = RandomForestRegressor(
            n_estimators=300, max_depth=7, random_state=42, n_jobs=-1
        )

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

        voting_reg = CustomVotingRegressor(
            [xgb_model, lgbm_model, rf_model]
        )

        print(f"  [{target_name}] trained | train: {len(y_t)} | early_stop: {len(y_es)} | val: {len(X_val)}")

        models[target_name] = voting_reg
    return models


def main():
    print("Loading and preparing data...")
    X_train, X_test, Y_train_dict, Y_test_dict = prepare_data("data/final_ml_dataset.csv")

    print("Training classifiers...")
    clf_models = train_classifiers(X_train, Y_train_dict)

    print("Training regressors...")
    reg_models = train_regressors(X_train, Y_train_dict)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    model_dir = os.path.join("saved_models", f"model_v_{timestamp}")
    os.makedirs(model_dir, exist_ok=True)

    metrics = {}

    print("\nClassifier Evaluation")
    for name, entry in clf_models.items():
        clf = entry["model"]
        le = entry["encoder"]
        y_test_raw = Y_test_dict[name]
        y_test = le.transform(y_test_raw.astype(str))

        proba = clf.predict_proba(X_test)
        n_classes = len(le.classes_)
        if n_classes == 2:
            brier = brier_score_loss(y_test, proba[:, 1])
        else:
            y_onehot = label_binarize(y_test, classes=range(n_classes))
            brier = np.mean(
                [
                    brier_score_loss(y_onehot[:, i], proba[:, i])
                    for i in range(n_classes)
                ]
            )
        metrics[f"brier_{name}"] = float(brier)
        print(f"  [{name}] Brier Score: {brier:.6f}")
        
        plt.figure(figsize=(10, 8))
        for class_idx, class_name in enumerate(le.classes_):
            y_test_binary = (y_test == class_idx).astype(int)
            prob_class = proba[:, class_idx]
            
            CalibrationDisplay.from_predictions(
                y_test_binary, 
                prob_class, 
                n_bins=10, 
                name=f"Clasa {class_name}", 
                ax=plt.gca()
            )
            
        plt.title(f'Calibration Curve Multi-Class - {name}')
        plt.tight_layout()
        plt.savefig(os.path.join(model_dir, f"calibration_curve_{name}.png"))
        plt.close()

        y_pred = le.inverse_transform(np.argmax(proba, axis=1))
        cm = confusion_matrix(y_test_raw.astype(str), y_pred, labels=le.classes_)
        plt.figure(figsize=(6, 5))
        sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                     xticklabels=le.classes_, yticklabels=le.classes_)
        plt.title(f"Confusion Matrix - {name}")
        plt.xlabel("Predicted")
        plt.ylabel("Actual")
        plt.tight_layout()
        plt.savefig(os.path.join(model_dir, f"confusion_matrix_{name}.png"))
        plt.close()

    print("\nRegressor Evaluation")
    for name, reg in reg_models.items():
        y_test = Y_test_dict[name].values
        y_pred = reg.predict(X_test)
        mae = mean_absolute_error(y_test, y_pred)
        metrics[f"mae_{name}"] = float(mae)
        print(f"  [{name}] MAE: {mae:.4f}")

        plt.figure(figsize=(6, 6))
        plt.scatter(y_test, y_pred, alpha=0.4, edgecolors="k", linewidths=0.3)
        lims = [
            min(y_test.min(), y_pred.min()),
            max(y_test.max(), y_pred.max()),
        ]
        plt.plot(lims, lims, "r--", lw=1.5)
        plt.xlabel("Actual")
        plt.ylabel("Predicted")
        plt.title(f"Actual vs Predicted - {name}")
        plt.tight_layout()
        plt.savefig(os.path.join(model_dir, f"actual_vs_predicted_{name}.png"))
        plt.close()

    print("\nFeature Importance (XGBoost / FTR)")
    if "ftr" in clf_models:
        calibrated = clf_models["ftr"]["model"]
        custom_clf = calibrated.calibrated_classifiers_[0].estimator
        xgb = custom_clf.models[0]
        importances = xgb.feature_importances_
        feature_names = X_train.columns

        sorted_idx = np.argsort(importances)[::-1][:15]
        top_features = feature_names[sorted_idx]
        top_importances = importances[sorted_idx]

        plt.figure(figsize=(10, 6))
        plt.barh(range(len(top_features)), top_importances[::-1], color="steelblue")
        plt.yticks(range(len(top_features)), top_features[::-1])
        plt.xlabel("Importance")
        plt.title("Top 15 Feature Importance (XGBoost - FTR)")
        plt.tight_layout()
        plt.savefig(os.path.join(model_dir, "feature_importance.png"))
        plt.close()
        
        importances_df = pd.DataFrame({
            'Feature': X_train.columns,
            'Importance': xgb.feature_importances_
        }).sort_values(by='Importance', ascending=True) 
        
        importances_df.to_csv(os.path.join(model_dir, "feature_importances_complete.csv"), index=False)
        

    print("\nSaving models and metrics...")
    joblib.dump(clf_models, os.path.join(model_dir, "classifier_models.joblib"))
    joblib.dump(reg_models, os.path.join(model_dir, "regressor_models.joblib"))

    metadata = {
        "timestamp": timestamp,
        "metrics": metrics,
    }
    with open(os.path.join(model_dir, "metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)


    print(f"\nPipeline completed. Models and metrics saved to: {os.path.abspath(model_dir)}")


if __name__ == "__main__":
    main()
