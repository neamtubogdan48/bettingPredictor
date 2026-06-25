import hashlib
import json
import os
import joblib
import lightgbm
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import sklearn
import warnings
import xgboost
from datetime import datetime
from sklearn.calibration import CalibrationDisplay
from sklearn.exceptions import ConvergenceWarning
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    brier_score_loss,
    classification_report,
    confusion_matrix,
    mean_absolute_error,
)
from sklearn.preprocessing import label_binarize
from ml_trainer import prepare_data, train_classifiers, train_regressors

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=ConvergenceWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

matplotlib.use("Agg")


def main():
    print("Loading and preparing data...")
    X_train, X_test, Y_train_dict, Y_test_dict, df, split_idx = prepare_data("data/final_ml_dataset.csv")

    print("Training classifiers...")
    clf_models = train_classifiers(X_train, Y_train_dict)

    print("Training regressors...")
    reg_models = train_regressors(X_train, Y_train_dict)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    model_dir = os.path.join("saved_models", f"model_v_{timestamp}")
    try:
        os.makedirs(model_dir, exist_ok=True)
    except OSError as e:
        raise RuntimeError(f"Failed to create output directory {model_dir}: {e}")

    metrics = {}

    # Classifier Evaluation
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
        
        # Classification report and confusion matrix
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

    # Regressor Evaluation
    for name, reg in reg_models.items():
        y_test = Y_test_dict[name].values
        y_pred = reg.predict(X_test)
        mae = mean_absolute_error(y_test, y_pred)
        metrics[f"mae_{name}"] = float(mae)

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

    # Feature Importance for the FTR classifier
    if "ftr" in clf_models:
        calibrated = clf_models["ftr"]["model"]
        le = clf_models["ftr"]["encoder"]
        y_test_raw = Y_test_dict["ftr"]
        y_test = le.transform(y_test_raw.astype(str))

        result = permutation_importance(
            calibrated, X_test, y_test,
            n_repeats=5, random_state=42, n_jobs=-1, scoring='neg_log_loss',
        )
        importances = result.importances_mean
        feature_names = X_train.columns

        sorted_idx = np.argsort(importances)[::-1][:15]
        top_features = feature_names[sorted_idx]
        top_importances = importances[sorted_idx]

        plt.figure(figsize=(10, 6))
        plt.barh(range(len(top_features)), top_importances[::-1], color="steelblue")
        plt.yticks(range(len(top_features)), top_features[::-1])
        plt.xlabel("Importance (Permutation)")
        plt.title("Top 15 Feature Importance (Permutation — FTR)")
        plt.tight_layout()
        plt.savefig(os.path.join(model_dir, "feature_importance.png"))
        plt.close()

        importances_df = pd.DataFrame({
            'Feature': feature_names,
            'Importance': importances,
            'Importance_Std': result.importances_std,
        }).sort_values(by='Importance', ascending=True)

        importances_df.to_csv(os.path.join(model_dir, "feature_importances_complete.csv"), index=False)


    print("\nSaving models and metrics...")
    try:
        joblib.dump(clf_models, os.path.join(model_dir, "classifier_models.joblib"))
        joblib.dump(reg_models, os.path.join(model_dir, "regressor_models.joblib"))
    except Exception as e:
        raise RuntimeError(f"Failed to save model files to {model_dir}: {e}")

    metadata = {
        "timestamp": timestamp,
        "metrics": metrics,
        "library_versions": {
            "scikit-learn": sklearn.__version__,
            "xgboost": xgboost.__version__,
            "lightgbm": lightgbm.__version__,
            "joblib": joblib.__version__,
            "numpy": np.__version__,
        },
        "dataset": {
            "n_samples": len(df),
            "n_features": X_train.shape[1],
            "feature_names": list(X_train.columns),
            "train_date_range": [str(df["date"].iloc[:split_idx].min()), str(df["date"].iloc[:split_idx].max())],
            "test_date_range": [str(df["date"].iloc[split_idx:].min()), str(df["date"].iloc[split_idx:].max())],
        },
    }
    for fname in ["classifier_models.joblib", "regressor_models.joblib"]:
        fpath = os.path.join(model_dir, fname)
        try:
            with open(fpath, "rb") as f:
                metadata[f"sha256_{fname}"] = hashlib.sha256(f.read()).hexdigest()
        except (OSError, IOError) as e:
            print(f"  Warning: Failed to compute SHA256 for {fname}: {e}")
            metadata[f"sha256_{fname}"] = "unavailable"
    try:
        with open(os.path.join(model_dir, "metadata.json"), "w") as f:
            json.dump(metadata, f, indent=2)
    except (OSError, IOError) as e:
        raise RuntimeError(f"Failed to write metadata.json: {e}")

    print(f"\nPipeline completed. Models and metrics saved to: {os.path.abspath(model_dir)}")


if __name__ == "__main__":
    main()
