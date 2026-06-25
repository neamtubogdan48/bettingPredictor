import numpy as np
from scipy.stats import poisson, skellam


# Class for mathematical computations
class MathEngine:
    # Compute Poisson probabilities for over/under a given line
    @staticmethod
    def get_poisson_over_under(lambda_val: float, line: float) -> dict[str, float]:
        if lambda_val <= 0:
            return {"over": 0.0, "under": 1.0}
        k = int(np.floor(line))
        p_under = poisson.cdf(k, lambda_val)
        p_over = poisson.sf(k, lambda_val)
        return {"over": float(p_over), "under": float(p_under)}

    # Compute Poisson probabilities for a range of goals
    @staticmethod
    def get_poisson_interval(lambda_val: float, min_val: int, max_val: int) -> float:
        if lambda_val <= 0:
            return 1.0 if min_val <= 0 <= max_val else 0.0
        k_range = np.arange(min_val, max_val + 1)
        p_sum = poisson.pmf(k_range, lambda_val).sum()
        return float(p_sum)

    # Compute Skellam probabilities for 1X2 outcomes
    @staticmethod
    def get_skellam_1x2(lambda_home: float, lambda_away: float) -> dict[str, float]:
        if lambda_home <= 0 and lambda_away <= 0:
            return {"1": 0.0, "X": 1.0, "2": 0.0}
        p_home = skellam.sf(0, lambda_home, lambda_away)
        p_draw = skellam.pmf(0, lambda_home, lambda_away)
        p_away = skellam.cdf(-1, lambda_home, lambda_away)
        return {"1": float(p_home), "X": float(p_draw), "2": float(p_away)}

    # Compute the exact score matrix for home and away teams
    @staticmethod
    def get_exact_score_matrix(
        lambda_home: float, lambda_away: float, max_goals: int = 5
    ) -> list[list[float]]:
        k_range = np.arange(0, max_goals + 1)
        home_pmf = poisson.pmf(k_range, lambda_home)
        away_pmf = poisson.pmf(k_range, lambda_away)
        matrix = np.outer(home_pmf, away_pmf)
        return matrix.tolist()
