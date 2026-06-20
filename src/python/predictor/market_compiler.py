import numpy as np
from scipy.stats import poisson, skellam

from src.python.predictor.math_engine import MathEngine


class MarketCompiler:
    _GOAL_LINES: list[float] = [0.5, 1.5, 2.5, 3.5, 4.5]
    _HALF_GOAL_LINES: list[float] = [0.5, 1.5, 2.5]
    _CORNER_MATCH_LINES: list[float] = [5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5]
    _CORNER_TEAM_LINES: list[float] = [1.5, 2.5, 3.5, 4.5, 5.5, 6.5]
    _CARD_MATCH_LINES: list[float] = [2.5, 3.5, 4.5, 5.5]
    _CARD_TEAM_LINES: list[float] = [1.5, 2.5, 3.5]
    _SHOT_MATCH_LINES: list[float] = [18.5, 20.5, 22.5, 24.5]
    _SHOT_TEAM_LINES: list[float] = [9.5, 10.5, 11.5, 12.5]
    _SHOT_TARGET_MATCH_LINES: list[float] = [7.5, 8.5, 9.5, 10.5]
    _SHOT_TARGET_TEAM_LINES: list[float] = [3.5, 4.5, 5.5]
    _FOUL_MATCH_LINES: list[float] = [22.5, 24.5, 26.5, 28.5]
    _FOUL_TEAM_LINES: list[float] = [11.5, 12.5, 13.5, 14.5]
    _MAX_GOALS: int = 10

    def __init__(self, inference_result: dict):
        self.probas: dict = inference_result["probabilities"]
        self.l: dict = inference_result["lambda"]
        self.l_h: float = self.l["home"]["goals"]
        self.l_a: float = self.l["away"]["goals"]
        self.l_match: float = self.l["match"]["total_goals"]
        self.l_h1: float = self.l["home"]["1h_goals"]
        self.l_a1: float = self.l["away"]["1h_goals"]
        self.l_h2: float = self.l["home"]["2h_goals"]
        self.l_a2: float = self.l["away"]["2h_goals"]
        self.l_r1: float = self.l_h1 + self.l_a1
        self.l_r2: float = self.l_h2 + self.l_a2

        raw_matrix = MathEngine.get_exact_score_matrix(
            self.l_h, self.l_a, self._MAX_GOALS
        )
        self._matrix: np.ndarray = np.array(raw_matrix)
        self._i_grid, self._j_grid = np.ogrid[0:self._MAX_GOALS + 1, 0:self._MAX_GOALS + 1]

    @staticmethod
    def _pct(val: float) -> float:
        return round(val * 100.0, 6)

    def _ou_block(self, lam: float, lines: list[float]) -> dict:
        result: dict = {}
        for line in lines:
            ou = MathEngine.get_poisson_over_under(lam, line)
            label = str(line)
            result[label] = {
                "over": self._pct(ou["over"]),
                "under": self._pct(ou["under"]),
            }
        return result

    def compile_all_markets(self) -> dict:
        M = self._matrix
        ig, jg = self._i_grid, self._j_grid

        m1x2_clf = {k: self._pct(v) for k, v in self.probas["ftr"].items()}

        p1_mat = float(np.sum(np.tril(M, -1)))
        pX_mat = float(np.trace(M))
        p2_mat = float(np.sum(np.triu(M, 1)))
        m1x2_mat = {
            "1": self._pct(p1_mat),
            "X": self._pct(pX_mat),
            "2": self._pct(p2_mat),
        }

        dc = {
            "1X": self._pct(p1_mat + pX_mat),
            "X2": self._pct(pX_mat + p2_mat),
            "12": self._pct(p1_mat + p2_mat),
        }

        denom_dnb = p1_mat + p2_mat
        dnb = {
            "home": self._pct(p1_mat / denom_dnb) if denom_dnb > 0 else 0.0,
            "away": self._pct(p2_mat / denom_dnb) if denom_dnb > 0 else 0.0,
        }

        ft = self.probas["ftr"]
        ht = self.probas["htr"]
        htft = self.probas["ht_ft"]
        ht_or_ft = {
            "1": self._pct(ht["1"] + ft["1"] - htft.get("1/1", 0)),
            "X": self._pct(ht["X"] + ft["X"] - htft.get("X/X", 0)),
            "2": self._pct(ht["2"] + ft["2"] - htft.get("2/2", 0)),
        }

        mx = {}
        mask_home_win = ig > jg
        mask_draw = ig == jg
        mask_away_win = ig < jg
        mask_over = ig + jg >= 3
        mask_under = ig + jg <= 2
        mask_gg = (ig >= 1) & (jg >= 1)

        mx["1_and_over_2.5"] = self._pct(float(np.sum(M[mask_home_win & mask_over])))
        mx["X_and_over_2.5"] = self._pct(float(np.sum(M[mask_draw & mask_over])))
        mx["2_and_over_2.5"] = self._pct(float(np.sum(M[mask_away_win & mask_over])))
        mx["1_and_under_2.5"] = self._pct(float(np.sum(M[mask_home_win & mask_under])))
        mx["X_and_under_2.5"] = self._pct(float(np.sum(M[mask_draw & mask_under])))
        mx["2_and_under_2.5"] = self._pct(float(np.sum(M[mask_away_win & mask_under])))

        mx["1_and_gg"] = self._pct(float(np.sum(M[mask_home_win & mask_gg])))
        mx["X_and_gg"] = self._pct(float(np.sum(M[mask_draw & mask_gg])))
        mx["2_and_gg"] = self._pct(float(np.sum(M[mask_away_win & mask_gg])))

        mask_home_dc = ig >= jg
        mask_away_dc = ig <= jg
        mask_btts = ig != jg

        mx["1X_and_over_2.5"] = self._pct(float(np.sum(M[mask_home_dc & mask_over])))
        mx["X2_and_over_2.5"] = self._pct(float(np.sum(M[mask_away_dc & mask_over])))
        mx["12_and_over_2.5"] = self._pct(float(np.sum(M[mask_btts & mask_over])))
        mx["1X_and_under_2.5"] = self._pct(float(np.sum(M[mask_home_dc & mask_under])))
        mx["X2_and_under_2.5"] = self._pct(float(np.sum(M[mask_away_dc & mask_under])))
        mx["12_and_under_2.5"] = self._pct(float(np.sum(M[mask_btts & mask_under])))

        mx["1X_and_gg"] = self._pct(float(np.sum(M[mask_home_dc & mask_gg])))
        mx["X2_and_gg"] = self._pct(float(np.sum(M[mask_away_dc & mask_gg])))
        mx["12_and_gg"] = self._pct(float(np.sum(M[mask_btts & mask_gg])))

        mx["gg3_plus"] = self._pct(float(np.sum(M[mask_gg & mask_over])))

        goals: dict = {}
        goals["total"] = self._ou_block(self.l_match, self._GOAL_LINES)
        goals["home"] = self._ou_block(self.l_h, self._GOAL_LINES)
        goals["away"] = self._ou_block(self.l_a, self._GOAL_LINES)

        goals["total_intervals"] = {
            "0_to_1": self._pct(MathEngine.get_poisson_interval(self.l_match, 0, 1)),
            "2_to_3": self._pct(MathEngine.get_poisson_interval(self.l_match, 2, 3)),
            "4_plus": self._pct(MathEngine.get_poisson_over_under(self.l_match, 3.5)["over"]),
        }
        goals["home_intervals"] = {
            "0_to_1": self._pct(MathEngine.get_poisson_interval(self.l_h, 0, 1)),
            "2_to_3": self._pct(MathEngine.get_poisson_interval(self.l_h, 2, 3)),
            "4_plus": self._pct(MathEngine.get_poisson_over_under(self.l_h, 3.5)["over"]),
        }
        goals["away_intervals"] = {
            "0_to_1": self._pct(MathEngine.get_poisson_interval(self.l_a, 0, 1)),
            "2_to_3": self._pct(MathEngine.get_poisson_interval(self.l_a, 2, 3)),
            "4_plus": self._pct(MathEngine.get_poisson_over_under(self.l_a, 3.5)["over"]),
        }

        hsh = MathEngine.get_skellam_1x2(self.l_r1, self.l_r2)
        halves: dict = {
            "highest_scoring_half": {
                "1st": self._pct(hsh["1"]),
                "draw": self._pct(hsh["X"]),
                "2nd": self._pct(hsh["2"]),
            }
        }

        h_win_r1 = skellam.sf(0, self.l_h1, self.l_a1)
        h_win_r2 = skellam.sf(0, self.l_h2, self.l_a2)
        a_win_r1 = skellam.sf(0, self.l_a1, self.l_h1)
        a_win_r2 = skellam.sf(0, self.l_a2, self.l_h2)

        halves["home_wins_at_least_one_half"] = self._pct(1.0 - (1.0 - h_win_r1) * (1.0 - h_win_r2))
        halves["away_wins_at_least_one_half"] = self._pct(1.0 - (1.0 - a_win_r1) * (1.0 - a_win_r2))
        halves["home_wins_both_halves"] = self._pct(float(h_win_r1) * float(h_win_r2))
        halves["away_wins_both_halves"] = self._pct(float(a_win_r1) * float(a_win_r2))

        goal_r1 = 1.0 - poisson.cdf(0, self.l_r1)
        goal_r2 = 1.0 - poisson.cdf(0, self.l_r2)
        halves["goal_in_both_halves"] = self._pct(float(goal_r1 * goal_r2))

        halves["home_1h_over_under"] = self._ou_block(self.l_h1, self._HALF_GOAL_LINES)
        halves["away_1h_over_under"] = self._ou_block(self.l_a1, self._HALF_GOAL_LINES)
        halves["home_2h_over_under"] = self._ou_block(self.l_h2, self._HALF_GOAL_LINES)
        halves["away_2h_over_under"] = self._ou_block(self.l_a2, self._HALF_GOAL_LINES)

        stats: dict = {}
        stat_specs: list[tuple[str, str, str, list[float], list[float]]] = [
            ("corners", "total_corners", "corners", self._CORNER_MATCH_LINES, self._CORNER_TEAM_LINES),
            ("cards", "total_cards", "cards", self._CARD_MATCH_LINES, self._CARD_TEAM_LINES),
            ("shots", "total_shots", "shots", self._SHOT_MATCH_LINES, self._SHOT_TEAM_LINES),
            ("shots_target", "total_shots_target", "shots_target", self._SHOT_TARGET_MATCH_LINES, self._SHOT_TARGET_TEAM_LINES),
            ("fouls", "total_fouls", "fouls", self._FOUL_MATCH_LINES, self._FOUL_TEAM_LINES),
        ]

        for label, match_key, team_key, match_lines, team_lines in stat_specs:
            block: dict = {}
            lam_match = self.l["match"][match_key]
            lam_home = self.l["home"][team_key]
            lam_away = self.l["away"][team_key]

            block["match_over_under"] = self._ou_block(lam_match, match_lines)
            block["home_over_under"] = self._ou_block(lam_home, team_lines)
            block["away_over_under"] = self._ou_block(lam_away, team_lines)

            s1x2 = MathEngine.get_skellam_1x2(lam_home, lam_away)
            block["1x2"] = {
                "1": self._pct(s1x2["1"]),
                "X": self._pct(s1x2["X"]),
                "2": self._pct(s1x2["2"]),
            }
            stats[label] = block

        flat_indices = np.argsort(M.ravel())[::-1]
        top_3 = []
        for flat_idx in flat_indices[:3]:
            val = float(M.flat[flat_idx])
            if val > 0:
                i = flat_idx // (self._MAX_GOALS + 1)
                j = flat_idx % (self._MAX_GOALS + 1)
                top_3.append({"score": f"{i}-{j}", "probability": self._pct(val)})

        exact_def: dict = {
            "top_3_exact_scores": top_3,
            "clean_sheet": {
                "home": self._pct(float(poisson.pmf(0, self.l_a))),
                "away": self._pct(float(poisson.pmf(0, self.l_h))),
            },
        }

        home_wtn = float(np.sum(M[1:, 0]))
        away_wtn = float(np.sum(M[0, 1:]))
        exact_def["win_to_nil"] = {
            "home": self._pct(home_wtn),
            "away": self._pct(away_wtn),
        }

        diff_grid = ig - jg
        handicaps: dict = {
            "asian": {
                "home_minus_1.5": self._pct(float(np.sum(M[diff_grid >= 2]))),
                "home_minus_0.5": self._pct(float(np.sum(M[diff_grid >= 1]))),
                "home_plus_0.5": self._pct(float(np.sum(M[diff_grid >= 0]))),
                "home_plus_1.5": self._pct(float(np.sum(M[diff_grid >= -1]))),
            },
            "european": {
                "home_minus_1": {
                    "1": self._pct(float(np.sum(M[diff_grid >= 2]))),
                    "X": self._pct(float(np.sum(M[diff_grid == 1]))),
                    "2": self._pct(float(np.sum(M[diff_grid <= 0]))),
                },
                "home_plus_1": {
                    "1": self._pct(float(np.sum(M[diff_grid >= 0]))),
                    "X": self._pct(float(np.sum(M[diff_grid == -1]))),
                    "2": self._pct(float(np.sum(M[diff_grid <= -2]))),
                },
            },
        }

        return {
            "1x2": {"classifier": m1x2_clf, "poisson": m1x2_mat},
            "double_chance": dc,
            "dnb": dnb,
            "ht_or_ft": ht_or_ft,
            "matrix_combinations": mx,
            "goals": goals,
            "halves": halves,
            "stats": stats,
            "exact_defensive": exact_def,
            "handicaps": handicaps,
        }
