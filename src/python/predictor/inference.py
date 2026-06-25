import os
import joblib
import numpy as np
import pandas as pd
from typing import Optional, Union
from src.python.ml.ensemble import CustomSoftVotingClassifier, CustomVotingRegressor

# Mapping of regression model names to their corresponding sections and keys in the output dictionary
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


# InferenceEngine class for making predictions using pre-trained models
class InferenceEngine:
    def __init__(self, model_dir: str = "saved_models/current"):

        if not os.path.isdir(model_dir):
            raise FileNotFoundError(f"Production model directory not found: {model_dir}")

        # Load the classifier and regressor models from the specified directory
        self.model_dir = model_dir
        self._clf_models: dict = joblib.load(os.path.join(model_dir, "classifier_models.joblib"))
        self._reg_models: dict = joblib.load(os.path.join(model_dir, "regressor_models.joblib"))
        self._feature_names: list[str] = self._extract_feature_names()

    # Extract feature names from the first classifier model in the ensemble
    def _extract_feature_names(self) -> list[str]:
        calibrated = self._clf_models["ftr"]["model"]
        first_calibrator = calibrated.calibrated_classifiers_[0]
        custom_clf = first_calibrator.estimator
        xgb_model = custom_clf.models[0]
        return [str(f) for f in xgb_model.feature_names_in_]

    # Predict the match outcome and other statistics for a single match
    def predict_match(self, match_features: dict) -> dict:
        results = self.predict_matches([match_features])
        return results[0]

    # Predict the match outcomes and other statistics for a list of matches
    def predict_matches(self, list_of_features: list[dict]) -> list[dict]:
        if not list_of_features:
            return []

        # Create a DataFrame from the list of features
        X = pd.DataFrame(list_of_features, columns=self._feature_names)
        if list_of_features:
            all_input_keys = set().union(*(f.keys() for f in list_of_features))
            missing_cols = set(self._feature_names) - all_input_keys
            if missing_cols:
                raise KeyError(f"Missing features: {missing_cols}")

        n = len(list_of_features)

        # Perform predictions using the classifier and regressor models
        clf_results: dict[str, list] = {}
        for target_name, entry in self._clf_models.items():
            clf = entry["model"]
            le = entry["encoder"]
            proba_matrix = clf.predict_proba(X)
            class_labels = [str(c) for c in le.classes_]
            clf_results[target_name] = (proba_matrix, class_labels)

        reg_results: dict[str, list[float]] = {}
        for reg_name, reg in self._reg_models.items():
            preds = np.clip(reg.predict(X), 0.01, None).tolist()
            reg_results[reg_name] = preds

        # Compile the results into a structured format for each match
        results: list[dict] = []
        for i in range(n):
            probas: dict[str, Union[dict, float]] = {}
            # Iterate over the classifier results to extract probabilities for each target
            for target_name, (proba_matrix, class_labels) in clf_results.items():
                proba_row = proba_matrix[i]
                # Handle binary classification for "btts"
                if target_name == "btts":
                    probas[target_name] = float(proba_row[class_labels.index("1")])
                # Handle multi-class classification for other targets
                else:
                    probas[target_name] = {label: float(p) for label, p in zip(class_labels, proba_row)}

            lambdas: dict[str, Union[dict[str, float], float]] = {
                "match": {},
                "home": {},
                "away": {},
            }

            # Iterate over the regressor results to extract lambda values for each section
            for reg_name, pred_val in reg_results.items():
                section, key = _REG_TO_LAMBDA[reg_name]
                lambdas[section][key] = pred_val[i]

            # Append the compiled probabilities and lambda values for the current match to the results list
            results.append({
                "probabilities": probas,
                "lambda": lambdas,
            })

        return results
