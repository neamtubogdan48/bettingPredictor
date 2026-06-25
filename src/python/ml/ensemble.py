import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin, RegressorMixin


# Custom ensemble classes for soft voting classification and regression
class CustomSoftVotingClassifier(ClassifierMixin, BaseEstimator):
    
    def __init__(self, models=None):
        self.models = models

    def fit(self, X, y=None):
        self.classes_ = self.models[0].classes_
        for m in self.models[1:]:
            if not np.array_equal(m.classes_, self.classes_):
                raise ValueError(
                    f"Inconsistent classes_ across ensemble models: "
                    f"{m.classes_} != {self.classes_}"
                )
        return self

    # Compute the average predicted probabilities across all models
    def predict_proba(self, X):
        probas = [m.predict_proba(X) for m in self.models]
        return np.mean(probas, axis=0)

    # Predict the class with the highest average probability
    def predict(self, X):
        probas = self.predict_proba(X)
        return self.classes_[np.argmax(probas, axis=1)]


class CustomVotingRegressor(RegressorMixin, BaseEstimator):
    
    def __init__(self, models=None):
        self.models = models

    def fit(self, X, y=None):
        return self

    # Compute the average predictions across all models
    def predict(self, X):
        preds = [m.predict(X) for m in self.models]
        return np.mean(preds, axis=0)
