import os
import sys
from typing import Optional, Union

import joblib
import pandas as pd

from src.python.ml.ml_trainer import CustomSoftVotingClassifier, CustomVotingRegressor

sys.modules["__main__"].CustomSoftVotingClassifier = CustomSoftVotingClassifier
sys.modules["__main__"].CustomVotingRegressor = CustomVotingRegressor


class InferenceEngine:
    def __init__(self, model_dir: str = "saved_models/current"):

        if not os.path.isdir(model_dir):
            raise FileNotFoundError(f"Production model directory not found: {model_dir}")

        self.model_dir = model_dir
        self._clf_models: dict = joblib.load(os.path.join(model_dir, "classifier_models.joblib"))
        self._reg_models: dict = joblib.load(os.path.join(model_dir, "regressor_models.joblib"))
        self._feature_names: list[str] = self._extract_feature_names()

    def _extract_feature_names(self) -> list[str]:
        calibrated = self._clf_models["ftr"]["model"]
        first_calibrator = calibrated.calibrated_classifiers_[0]
        frozen_est = first_calibrator.estimator
        custom_clf = frozen_est.estimator
        xgb_model = custom_clf.models[0]
        return [str(f) for f in xgb_model.feature_names_in_]

    def predict_match(self, match_features: dict) -> dict:
        results = self.predict_matches([match_features])
        return results[0]

    def predict_matches(self, list_of_features: list[dict]) -> list[dict]:
        if not list_of_features:
            return []

        rows = []
        for feat in list_of_features:
            missing = set(self._feature_names) - set(feat.keys())
            if missing:
                raise KeyError(f"Missing features: {missing}")
            rows.append({k: feat[k] for k in self._feature_names})

        X = pd.DataFrame(rows, columns=self._feature_names)

        _REG_TO_LAMBDA = {
            "total_goals": ("match", "total_goals"),
            "1h_goals": ("match", "1h_goals"),
            "2h_goals": ("match", "2h_goals"),
            "total_corners": ("match", "total_corners"),
            "total_cards": ("match", "total_cards"),
            "total_shots": ("match", "total_shots"),
            "total_shots_target": ("match", "total_shots_target"),
            "total_fouls": ("match", "total_fouls"),
            "home_goals": ("home", "goals"),
            "home_1h_goals": ("home", "1h_goals"),
            "home_2h_goals": ("home", "2h_goals"),
            "home_corners": ("home", "corners"),
            "home_cards": ("home", "cards"),
            "home_shots": ("home", "shots"),
            "home_shots_target": ("home", "shots_target"),
            "home_fouls": ("home", "fouls"),
            "away_goals": ("away", "goals"),
            "away_1h_goals": ("away", "1h_goals"),
            "away_2h_goals": ("away", "2h_goals"),
            "away_corners": ("away", "corners"),
            "away_cards": ("away", "cards"),
            "away_shots": ("away", "shots"),
            "away_shots_target": ("away", "shots_target"),
            "away_fouls": ("away", "fouls"),
        }

        n = len(rows)

        clf_results: dict[str, list] = {}
        for target_name, entry in self._clf_models.items():
            clf = entry["model"]
            le = entry["encoder"]
            proba_matrix = clf.predict_proba(X)
            class_labels = [str(c) for c in le.classes_]
            clf_results[target_name] = (proba_matrix, class_labels)

        reg_results: dict[str, list[float]] = {}
        for reg_name, reg in self._reg_models.items():
            preds = [max(float(v), 0.01) for v in reg.predict(X)]
            reg_results[reg_name] = preds

        results: list[dict] = []
        for i in range(n):
            probas: dict[str, Union[dict, float]] = {}
            for target_name, (proba_matrix, class_labels) in clf_results.items():
                proba_row = proba_matrix[i]
                if target_name == "btts":
                    probas[target_name] = float(proba_row[class_labels.index("1")])
                else:
                    probas[target_name] = {label: float(p) for label, p in zip(class_labels, proba_row)}

            lambdas: dict[str, Union[dict[str, float], float]] = {
                "match": {},
                "home": {},
                "away": {},
            }

            for reg_name, pred_val in reg_results.items():
                section, key = _REG_TO_LAMBDA[reg_name]
                lambdas[section][key] = pred_val[i]

            results.append({
                "probabilities": probas,
                "lambda": lambdas,
            })

        return results
