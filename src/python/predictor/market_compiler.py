import numpy as np
from scipy.stats import poisson, skellam
from src.python.predictor.math_engine import MathEngine


# Class to compile various betting markets
class MarketCompiler:
    _GOAL_LINES: list[float] = [0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5]
    _GOAL_TEAM_LINES: list[float] = [0.5, 1.5, 2.5, 3.5]
    _HALF_GOAL_LINES: list[float] = [0.5, 1.5, 2.5, 3.5, 4.5]
    _HALF_GOAL_TEAM_LINES: list[float] = [0.5, 1.5, 2.5]
    _CORNER_MATCH_LINES: list[float] = [3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 12.5, 13.5, 14.5]
    _CORNER_TEAM_LINES: list[float] = [0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5]
    _CARD_MATCH_LINES: list[float] = [0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5]
    _CARD_TEAM_LINES: list[float] = [0.5, 1.5, 2.5, 3.5, 4.5]
    _SHOT_MATCH_LINES: list[float] = [13.5, 14.5, 15.5, 16.5, 17.5, 18.5, 19.5, 20.5, 21.5, 22.5, 23.5, 24.5, 25.5, 26.5, 27.5, 28.5, 29.5, 30.5, 31.5]
    _SHOT_TEAM_LINES: list[float] = [3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 12.5, 13.5, 14.5, 15.5, 16.5]
    _SHOT_TARGET_MATCH_LINES: list[float] = [3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 12.5, 13.5, 14.5, 15.5, 16.5, 17.5, 18.5, 19.5]
    _SHOT_TARGET_TEAM_LINES: list[float] = [0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 12.5]
    _FOUL_MATCH_LINES: list[float] = [14.5, 15.5, 16.5, 17.5, 18.5, 19.5, 20.5, 21.5, 22.5, 23.5, 24.5, 26.5, 27.5, 28.5, 29.5]
    _FOUL_TEAM_LINES: list[float] = [3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 12.5, 13.5, 14.5, 15.5, 16.5]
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
            

        # Generate the exact score probability matrix and grid indices
        raw_matrix = MathEngine.get_exact_score_matrix(
            self.l_h, self.l_a, self._MAX_GOALS
        )
        self._matrix: np.ndarray = np.array(raw_matrix)
        self._i_grid, self._j_grid = np.ogrid[0:self._MAX_GOALS + 1, 0:self._MAX_GOALS + 1]

    # Convert a probability value to a percentage with rounding 
    @staticmethod
    def _pct(val: float) -> float:
        return round(val * 100.0, 6)

    # Compute over/under probabilities for a given lambda and list of lines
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

    # Compile all betting markets based on the probability matrix and lambda values
    def compile_all_markets(self) -> dict:
        # Extract the probability matrix and grid indices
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
        mask_ngg = (ig == 0) | (jg == 0)

        mask_home_dc = ig >= jg
        mask_away_dc = ig <= jg
        mask_btts = ig != jg

        # Matrix Combinations: Match Result / Double Chance & Total Goals
        for line_value in [0.5, 1.5, 2.5, 3.5, 4.5]:
            over_threshold = int(line_value) + 1
            under_threshold = int(line_value)
            mask_over_line = ig + jg >= over_threshold
            mask_under_line = ig + jg <= under_threshold
            line_label = str(line_value)

            for result_key, result_mask in [
                ("1", mask_home_win), ("X", mask_draw), ("2", mask_away_win),
            ]:
                mx[f"{result_key}_and_over_{line_label}"] = self._pct(float(np.sum(M[result_mask & mask_over_line])))
                mx[f"{result_key}_and_under_{line_label}"] = self._pct(float(np.sum(M[result_mask & mask_under_line])))

            for dc_key, dc_mask in [
                ("1X", mask_home_dc), ("X2", mask_away_dc), ("12", mask_btts),
            ]:
                mx[f"{dc_key}_and_over_{line_label}"] = self._pct(float(np.sum(M[dc_mask & mask_over_line])))
                if not (dc_key == "12" and line_value == 0.5):
                    mx[f"{dc_key}_and_under_{line_label}"] = self._pct(float(np.sum(M[dc_mask & mask_under_line])))

        # Matrix Combinations: Match Result / Double Chance & GG
        for result_key, result_mask in [
            ("1", mask_home_win), ("X", mask_draw), ("2", mask_away_win),
        ]:
            mx[f"{result_key}_and_gg"] = self._pct(float(np.sum(M[result_mask & mask_gg])))
            mx[f"{result_key}_and_ngg"] = self._pct(float(np.sum(M[result_mask & mask_ngg])))

        for dc_key, dc_mask in [
            ("1X", mask_home_dc), ("X2", mask_away_dc), ("12", mask_btts),
        ]:
            mx[f"{dc_key}_and_gg"] = self._pct(float(np.sum(M[dc_mask & mask_gg])))
            mx[f"{dc_key}_and_ngg"] = self._pct(float(np.sum(M[dc_mask & mask_ngg])))

        p_gg = float(np.sum(M[mask_gg]))
        p_gg3 = float(np.sum(M[mask_gg & mask_over]))
        mask_over_3_5 = ig + jg >= 4
        p_over_2_5 = float(np.sum(M[mask_over]))
        p_over_3_5 = float(np.sum(M[mask_over_3_5]))
        p_gg_and_over_3_5 = float(np.sum(M[mask_gg & mask_over_3_5]))
        btts_markets: dict = {
            "gg": {
                "yes": self._pct(p_gg),
                "no": self._pct(1.0 - p_gg),
            },
            "gg_and_over_2.5": {
                "yes": self._pct(p_gg3),
                "no": self._pct(1.0 - p_gg3),
            },
            "gg_or_over_2.5": {
                "yes": self._pct(p_gg + p_over_2_5 - p_gg3),
                "no": self._pct(1.0 - (p_gg + p_over_2_5 - p_gg3)),
            },
            "gg_or_over_3.5": {
                "yes": self._pct(p_gg + p_over_3_5 - p_gg_and_over_3_5),
                "no": self._pct(1.0 - (p_gg + p_over_3_5 - p_gg_and_over_3_5)),
            },
            "gg_and_over_3.5": {
                "yes": self._pct(p_gg_and_over_3_5),
                "no": self._pct(1.0 - p_gg_and_over_3_5),
            },
        }

        goals: dict = {}
        goals["total"] = self._ou_block(self.l_match, self._GOAL_LINES)
        goals["home"] = self._ou_block(self.l_h, self._GOAL_TEAM_LINES)
        goals["away"] = self._ou_block(self.l_a, self._GOAL_TEAM_LINES)

        goals["total_intervals"] = {
            "1_to_2": self._pct(MathEngine.get_poisson_interval(self.l_match, 1, 2)),
            "1_to_3": self._pct(MathEngine.get_poisson_interval(self.l_match, 1, 3)),
            "1_to_4": self._pct(MathEngine.get_poisson_interval(self.l_match, 1, 4)),
            "1_to_5": self._pct(MathEngine.get_poisson_interval(self.l_match, 1, 5)),
            "1_to_6": self._pct(MathEngine.get_poisson_interval(self.l_match, 1, 6)),
            "2_to_3": self._pct(MathEngine.get_poisson_interval(self.l_match, 2, 3)),
            "2_to_4": self._pct(MathEngine.get_poisson_interval(self.l_match, 2, 4)),
            "2_to_5": self._pct(MathEngine.get_poisson_interval(self.l_match, 2, 5)),
            "2_to_6": self._pct(MathEngine.get_poisson_interval(self.l_match, 2, 6)),
            "3_to_4": self._pct(MathEngine.get_poisson_interval(self.l_match, 3, 4)),
            "3_to_5": self._pct(MathEngine.get_poisson_interval(self.l_match, 3, 5)),
            "3_to_6": self._pct(MathEngine.get_poisson_interval(self.l_match, 3, 6)),
            "4_to_5": self._pct(MathEngine.get_poisson_interval(self.l_match, 4, 5)),
            "4_to_6": self._pct(MathEngine.get_poisson_interval(self.l_match, 4, 6)),
            "5_to_6": self._pct(MathEngine.get_poisson_interval(self.l_match, 5, 6)),
        }
        goals["home_intervals"] = {
            "1_to_2": self._pct(MathEngine.get_poisson_interval(self.l_h, 1, 2)),
            "1_to_3": self._pct(MathEngine.get_poisson_interval(self.l_h, 1, 3)),
            "1_to_4": self._pct(MathEngine.get_poisson_interval(self.l_h, 1, 4)),
            "2_to_3": self._pct(MathEngine.get_poisson_interval(self.l_h, 2, 3)),
            "2_to_4": self._pct(MathEngine.get_poisson_interval(self.l_h, 2, 4)),
            "3_to_4": self._pct(MathEngine.get_poisson_interval(self.l_h, 3, 4)),
        }
        goals["away_intervals"] = {
            "1_to_2": self._pct(MathEngine.get_poisson_interval(self.l_a, 1, 2)),
            "1_to_3": self._pct(MathEngine.get_poisson_interval(self.l_a, 1, 3)),
            "1_to_4": self._pct(MathEngine.get_poisson_interval(self.l_a, 1, 4)),
            "2_to_3": self._pct(MathEngine.get_poisson_interval(self.l_a, 2, 3)),
            "2_to_4": self._pct(MathEngine.get_poisson_interval(self.l_a, 2, 4)),
            "3_to_4": self._pct(MathEngine.get_poisson_interval(self.l_a, 3, 4)),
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
        p_goal_both_halves = float(goal_r1 * goal_r2)
        halves["goal_in_both_halves"] = {
            "yes": self._pct(p_goal_both_halves),
            "no": self._pct(1.0 - p_goal_both_halves),
        }

        halves["home_1h_over_under"] = self._ou_block(self.l_h1, self._HALF_GOAL_TEAM_LINES)
        halves["away_1h_over_under"] = self._ou_block(self.l_a1, self._HALF_GOAL_TEAM_LINES)
        halves["home_2h_over_under"] = self._ou_block(self.l_h2, self._HALF_GOAL_TEAM_LINES)
        halves["away_2h_over_under"] = self._ou_block(self.l_a2, self._HALF_GOAL_TEAM_LINES)
        halves["match_1h_over_under"] = self._ou_block(self.l_r1, self._HALF_GOAL_LINES)
        halves["match_2h_over_under"] = self._ou_block(self.l_r2, self._HALF_GOAL_LINES)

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

        # Identify the top 3 exact score combinations based on the probability matrix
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
                "home_minus_2.5": self._pct(float(np.sum(M[diff_grid >= 3]))),
                "home_minus_1.5": self._pct(float(np.sum(M[diff_grid >= 2]))),
                "home_minus_0.5": self._pct(float(np.sum(M[diff_grid >= 1]))),
                "home_plus_0.5":  self._pct(float(np.sum(M[diff_grid >= 0]))),
                "home_plus_1.5":  self._pct(float(np.sum(M[diff_grid >= -1]))),
                "home_plus_2.5":  self._pct(float(np.sum(M[diff_grid >= -2]))),
                "away_minus_2.5": self._pct(float(np.sum(M[diff_grid <= -3]))),
                "away_minus_1.5": self._pct(float(np.sum(M[diff_grid <= -2]))),
                "away_minus_0.5": self._pct(float(np.sum(M[diff_grid <= -1]))),
                "away_plus_0.5":  self._pct(float(np.sum(M[diff_grid <= 0]))),
                "away_plus_1.5":  self._pct(float(np.sum(M[diff_grid <= 1]))),
                "away_plus_2.5":  self._pct(float(np.sum(M[diff_grid <= 2]))),
            },
            "european": {
                "home_minus_3": {
                    "1": self._pct(float(np.sum(M[diff_grid >= 4]))),
                    "X": self._pct(float(np.sum(M[diff_grid == 3]))),
                    "2": self._pct(float(np.sum(M[diff_grid <= 2]))),
                },
                "home_minus_2": {
                    "1": self._pct(float(np.sum(M[diff_grid >= 3]))),
                    "X": self._pct(float(np.sum(M[diff_grid == 2]))),
                    "2": self._pct(float(np.sum(M[diff_grid <= 1]))),
                },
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
                "home_plus_2": {
                    "1": self._pct(float(np.sum(M[diff_grid >= -1]))),
                    "X": self._pct(float(np.sum(M[diff_grid == -2]))),
                    "2": self._pct(float(np.sum(M[diff_grid <= -3]))),
                },
                "home_plus_3": {
                    "1": self._pct(float(np.sum(M[diff_grid >= -2]))),
                    "X": self._pct(float(np.sum(M[diff_grid == -3]))),
                    "2": self._pct(float(np.sum(M[diff_grid <= -4]))),
                },
            },
        }

        return {
            "1x2": {"classifier": m1x2_clf, "poisson": m1x2_mat},
            "double_chance": dc,
            "dnb": dnb,
            "ht_or_ft": ht_or_ft,
            "btts": btts_markets,
            "matrix_combinations": mx,
            "goals": goals,
            "halves": halves,
            "stats": stats,
            "exact_defensive": exact_def,
            "handicaps": handicaps,
        }
