# Betting Predictor

An ML-driven football match prediction platform. The system downloads historical match data from Football-Data.co.uk, engineers feature vectors with decay-weighted rolling averages and attack/defense strength ratios, trains ensemble classifiers and regressors (XGBoost, LightGBM, RandomForest) on 20+ target variables, and generates pre-match probability distributions using Poisson and Skellam models. Predictions and analytics are served through a FastAPI REST layer and consumed by a dark-themed Next.js dashboard.

---

## Requirements

- **PostgreSQL** 14+ (local or remote)
- **Python** 3.10+ with pip
- **Node.js** 20+ (pnpm recommended)
- **Git**

---

## Getting Started

### 1. Database

```bash
# Create the database
createdb bettingPredictor

# Set the connection string in a .env file at the project root:
# DATABASE_URL=postgresql://postgres:1234@localhost:5432/bettingPredictor
```

### 2. Data Pipeline

Downloads raw CSV archives from Football-Data.co.uk, transforms and cleans them, computes standings history, and generates the ML training dataset.

```bash
python -m src.python.ds.run_data
```

What happens:
- Downloads historical match CSVs and upcoming fixtures CSV.
- Parses date/time columns, derives season from date (July–June split), and renames columns to normalized snake_case (including legacy column name mapping for `BbAv*` → `Avg*`).
- Inserts records into the `matches` table, then computes per-season standings history.
- Populates the `fixtures` table with upcoming matches.
- Creates and refreshes the `mv_team_season_stats` materialized view.
- Builds `data/final_ml_dataset.csv` with engineered features.

### 3. Train Models

```bash
python -m src.python.ml.run_ml
```

Output: a timestamped directory under `saved_models/` containing:
- `classifier_models.joblib` - calibrated soft-voting ensembles for categorical targets (FTR, HTR, HT/FT, BTTS).
- `regressor_models.joblib` - voting regressors for numeric targets (goals, corners, cards, shots, fouls).
- `metadata.json` - training config, evaluation metrics, feature names, library versions, dataset date ranges, and SHA-256 checksums.
- Calibration curves, confusion matrices, and permutation-based feature importance plots.

Copy the best-performing model directory to `saved_models/current` for inference:

```bash
# Example (adjust timestamp to match your output)
cp -r saved_models/model_v_20250622_1430 saved_models/current
```

### 4. FastAPI Server

```bash
python -m uvicorn src.api.main:app --reload --port 8000
```

- **`GET /schedule?target_date=YYYY-MM-DD`** - returns fixtures grouped by competition for a given date, including final results for previous matches.
- **`GET /fixtures/{id}/analysis`** - returns full match analysis: standings, rolling averages, recent form, head-to-head data, and stored prediction payload (if available).
- Both endpoints require the `X-API-Key` header (default: `change-me`, overridable via the `API_KEY` environment variable in `.env`).
- Rate-limited: 20 req/min for schedule, 10 req/min for analysis.

### 5. React Frontend

```bash
cd src/react
pnpm install
pnpm dev
```

The dashboard runs on `http://localhost:3000` and expects the API at `http://localhost:8000` (configurable via `NEXT_PUBLIC_API_URL` in `.env.local`).

---

## Architecture Breakdown

### Data Science (`src/python/ds`)

The data pipeline is orchestrated by `run_data.py` and proceeds through five phases:

**Phase 0 - Ingestion (`data_loader.py`):** Downloads `data.zip` (historical matches) and `fixtures.csv` from Football-Data.co.uk for a given season code. Maintains a backup directory; if the download fails, the previous dataset is restored automatically. Excludes incomplete or low-tier league CSV files (E2, E3, EC, SC0–SC3).

**Phase 1.A–B - Transform (`data_transformer.py`):** Loads CSV files one at a time with robust error handling. Maps legacy column names (`BbAvH` → `AvgH`, etc.) to standardize across seasons. Sets missing `Div` values from the filename. Loads typed dtypes (Int64 for stats, Float64 for odds, category for division/result), then:
- Renames columns (`HomeTeam` → `home_team`, `HS` → `home_shots`, `AS` → `away_shots`, `Avg>2.5` → `avg_over25`, etc.).
- Converts dates with `dayfirst=True` and `format="mixed"`, coerces invalid dates to NaT.
- Derives the `season` column based on month (July cutoff).
- Fills missing `time` with `15:00` and parses to `datetime.time`.

**Phase 1.C - Populate (`data_populator.py`):** Bulk-inserts cleaned records into the `matches` table. Then iterates over all matches in chronological order to build `standings_history`: for each match, it records each team's points/wins/draws/losses *before* the match, then updates the running totals based on the result (3 pts for win, 1 for draw).

**Phase 2 - Feature Engineering (`feature_engineering.py`):** For every match, generates one row in the ML dataset by computing:

- **Target variables:** 20+ columns covering FTR, HTR, HT/FT, BTTS, total goals, first-half goals, second-half goals, corners, cards, shots, shots on target, fouls - both aggregate and per-team.
- **Team form features:** Decay-weighted rolling averages over the last 5 matches. Weight = `exp(-0.05 * days_since_match) * (opponent_points + 1)`. Features include goals scored/conceded, shots, corners, fouls, cards, wins/draws/losses, both-team-scored - computed separately for the home and away perspective.
- **Rest days margin:** Difference in rest days between home and away team.
- **Attack/defense strength:** Home attack strength = home_avg_goals_scored / league home average. Defense strength follows the same ratio pattern.
- **Standings context:** Points delta between teams, absolute points for each team.
- **Market data:** Raw bookmaker odds (AvgH, AvgD, AvgA, Avg>2.5, Avg<2.5).

Rows with fewer than 3 past matches for either team are dropped (insufficient history).

---

### Machine Learning (`src/python/ml`)

**`ensemble.py`** defines two custom sklearn-compatible meta-estimators:

- **`CustomSoftVotingClassifier`:** Accepts a list of classifiers with matching `classes_` arrays. `predict_proba` returns the element-wise mean of all model probability matrices. `predict` returns the argmax across the averaged probabilities.
- **`CustomVotingRegressor`:** Accepts a list of regressors. `predict` returns the element-wise mean of all predictions.

**`ml_trainer.py`** contains the core training functions (`prepare_data`, `train_classifiers`, `train_regressors`):

**Data preparation:** Loads `final_ml_dataset.csv`, drops rows with any NaN, selects a curated subset of 36 features (form averages, attack/defense strengths, rest days, points, league averages, odds), and performs a **temporal train/test split** at the 80th percentile by date. A runtime assertion guards against data leakage.

**Target selection:**
- **Classifiers** (discrete targets): `ftr`, `htr`, `ht_ft`, `btts`
- **Regressors** (continuous targets): 20+ targets including `total_goals`, `1h_goals`, `2h_goals`, `total_corners`, `total_cards`, `total_shots`, `total_shots_target`, `total_fouls`, plus home/away variants for goals, 1h_goals, 2h_goals, corners, cards, shots, shots_target, fouls.

**Training protocol (per target):**
1. Split training data into train (70%), early-stopping validation (15%), and calibration (15%).
2. Train three base models with shared base hyperparameters:
   - **XGBoost:** 500 trees, max_depth=7, learning_rate=0.05, early stopping at 20 rounds, `scale_pos_weight` for binary imbalance.
   - **LightGBM:** 400 trees, max_depth=5, learning_rate=0.05, early stopping at 20 rounds.
   - **Random Forest:** 300 trees, max_depth=7, `class_weight="balanced"` for classifiers.
3. Wrap the three models in a `CustomSoftVotingClassifier` or `CustomVotingRegressor`.
4. For classifiers: calibrate probabilities via `CalibratedClassifierCV` (**isotonic** method) on the held-out calibration set.
5. For regressors: wrap each base model with `TransformedTargetRegressor` using `np.log1p` / `np.expm1` to handle skewed target distributions.

**`run_ml.py`** - standalone evaluation script: Imports `prepare_data`, `train_classifiers`, and `train_regressors` from `ml_trainer`, then runs the full training pipeline. Evaluation uses Brier score for classifiers (multi-class via one-vs-rest averaging), MAE for regressors. Saves calibration curves, confusion matrices, actual-vs-predicted scatter plots, **permutation-based** feature importance for the FTR model, and comprehensive metadata including SHA-256 checksums and library versions.

---

### Predictor (`src/python/predictor`)

**`inference.py`** - `InferenceEngine`: Loads serialized models from `saved_models/current`. The `_REG_TO_LAMBDA` mapping is defined at module level, mapping each regression target name to a `(section, key)` pair in the output dictionary. Accepts a list of feature dicts, constructs a DataFrame aligned to the training feature set, uses `np.clip(..., 0.01, None)` to floor predictions, and returns a list of inference results. Each result contains:
- `probabilities`: dict of classifier outputs (e.g., `{"ftr": {"1": 0.45, "X": 0.30, "2": 0.25}, "btts": 0.65, ...}`).
- `lambda`: dict of regression predictions organized by scope (`match`, `home`, `away`).

**`exporter.py`** - `WebExporter`: Handles prediction for upcoming fixtures. Pre-loads match and standings history into in-memory caches. For each fixture row:
1. Parses the date and derives the season.
2. Computes league averages from matches played before the fixture date.
3. Constructs a `_MatchProxy` object.
4. Builds feature vectors using the same `build_feature_row` function, with **memoized team form calculations** via `_memoized_team_form()` (results cached by `(team, date, is_home)` key to avoid redundant computation across fixtures).
5. Runs inference on all feature vectors in batch.
6. For each result, calls `MarketCompiler` to generate the full market tree, then upserts the prediction to the `predictions` table (JSONB payload).

**`run_predictions.py`** - entry point: Loads fixtures from the **database** via `get_session_factory()`. Filters to fixtures dated on or after today by default (set `fetch_all = True` to include past fixtures). Transforms ORM results to a DataFrame and runs the prediction pipeline.

**`math_engine.py`** - `MathEngine`: Static methods wrapping SciPy distributions:
- `get_poisson_over_under(lambda, line)`: CDF/SF for over/under on a given line.
- `get_poisson_interval(lambda, min, max)`: Sum of PMF over a goal range.
- `get_skellam_1x2(lambda_home, lambda_away)`: Skellam distribution CDF/SF to compute probability of home win, draw, away win for the difference of two Poisson variables.
- `get_exact_score_matrix(lambda_home, lambda_away, max_goals)`: Outer product of two Poisson PMF vectors to produce a (max_goals+1) × (max_goals+1) exact-score probability matrix.

**`market_compiler.py`** - `MarketCompiler`: Takes a single inference result and derives 400+ market probabilities:

- **1X2:** Both classifier-based probabilities and Poisson-derived (summed from the exact-score matrix).
- **Double Chance (1X, X2, 12):** Summed from the matrix.
- **Draw No Bet:** Conditional probability of home/away given no draw.
- **HT/FT:** Combined half-time and full-time probabilities via inclusion–exclusion.
- **BTTS Markets:** `gg` (yes/no), `gg_and_over_2.5`, `gg_or_over_2.5`, `gg_and_over_3.5`, `gg_or_over_3.5` - all computed as matrix-masked probabilities.
- **Matrix Combinations:** Match result / double chance combined with total goal lines (0.5, 1.5, 2.5, 3.5, 4.5) and both-team-scored / no-both-teams-scored.
- **Goals (Over/Under):** Total lines 0.5–7.5, team-specific lines 0.5–3.5. 
- **Goal intervals**: Total lines 1–2, 1–3, 1–4, 1–5, 1–6, 2–3, 2–4, 2–5, 2–6, 3–4, 3–5, 3–6, 4–5, 4–6, 5–6, team-specific lines 1–2, 1–3, 1–4, 1–5, 2–3, 2–4, 3-4.
- **Halves:** Highest-scoring half (Skellam on λ₁ vs λ₂), win at least one half / win both halves, `goal_in_both_halves`, over/under for each half (home/away 1h, home/away 2h, match 1h, match 2h) with total lines 0.5–4.5, team halves: 0.5–2.5.
- **Statistics:** Corners, cards, shots, shots on target, fouls - each with match/home/away over/under lines and Skellam-based 1X2 for team-vs-team comparison.
- **Exact Scores:** Top 3 most probable scorelines from the matrix.
- **Clean Sheet / Win to Nil:** Poisson zero-goal probabilities and matrix-derived.
- **Handicaps:** Asian home (−2.5, −1.5, −0.5, +0.5, +1.5, +2.5) and away (−2.5, −1.5, −0.5, +0.5, +1.5, +2.5). European home (−3, −2, −1, +1, +2, +3) with three-way outcomes.

---

### Database (`src/database`)

**Schema (`models.py`):**

| Table | Key Columns | Purpose |
|---|---|---|
| `matches` | div, season, date, home_team, away_team, fthg, ftag, hthg, htag, ftr, htr, home_shots, away_shots, hst, ast, hc, hf, hy, hr, ac, af, ay, ar, avgh, avgd, avga, avg_over25, avg_under25 | Historical match results with full box-score statistics and pre-match odds. |
| `standings_history` | match_id (FK), season, date, team_name, points/wins/draws/losses_before_match | Point-in-time league position for each team before each match. |
| `fixtures` | date, time, home_team, away_team, div, season, avgh, avgd, avga | Upcoming matches with current market odds. |
| `predictions` | fixture_id (FK), payload (JSONB) | ML-generated prediction payload, stored as JSONB for schema flexibility. |

Unique constraint on `(home_team, away_team, season, date)` across both matches and fixtures prevents duplicates. Check constraints enforce `ftr IN ('H','D','A')` and non-negative goal counts.

**Session (`session.py`):** Singleton-pattern engine and session factory extracted to a dedicated module. Uses `python-dotenv` to load `DATABASE_URL` from a `.env` file at the project root. Raises `ValueError` if `DATABASE_URL` is not set. Configurable pool size (default: 10), max overflow (20), and `pool_pre_ping=True`.

**Materialized View (`views.py`):**

`mv_team_season_stats` aggregates per-team per-season per-division statistics by unioning home and away match records. It computes:
- Position ranking (overall, home-only, away-only) via `RANK() OVER (PARTITION BY season, div ORDER BY points DESC, goal_difference DESC)`.
- Per-venue averages for goals scored/conceded, shots, shots on target, corners, fouls, and cards (red cards weighted ×2).

The view is refreshed after each data pipeline run and is queried by the API for standings and team average data.

---

### API (`src/api`)

**Framework:** FastAPI with rate limiting (slowapi), CORS, and API key authentication.

**Endpoints:**

| Method | Path | Rate Limit | Description |
|---|---|---|---|
| GET | `/schedule?target_date=YYYY-MM-DD` | 20/min | Returns fixtures grouped by division for the given date. Includes final scores for past matches. | Matches are matched keyed by (home_team, away_team, date) with a Python-side SQLite workaround. |
| GET | `/fixtures/{fixture_id}/analysis` | 10/min | Full match intelligence: match info, standings, team averages, recent form (home/away/contextual), rolling averages (last 5), head-to-head history and aggregate stats, actual results for past fixtures. |

**Data flow for `get_match_analysis_data`:**

1. Joins `fixtures` → `predictions` on fixture_id (outer join - predictions may be absent).
2. Queries `mv_team_season_stats` for the fixture's season/division to build overall, home, and away standings tables.
3. Extracts home/away team averages from the MV row for the specific teams.
4. Executes a batched raw-SQL query (6 UNION ALL subqueries with tagged `_tag` columns) to fetch recent matches for both teams in a single round trip.
5. **Sorts** the fetched matches by date descending (recent_matches sorted explicitly), then computes rolling averages.
6. Computes rolling averages over the last 5 matches for each context (goals, shots, shots on target, corners, fouls, cards).
7. Fetches head-to-head matches (both orderings) and computes aggregate H2H stats.
8. For past fixtures, fetches the actual match result for outcome evaluation.

**Security:** API key validation via `X-API-Key` header. Uses `python-dotenv` to load `API_KEY` from `.env` (default: `change-me`).

**CORS:** Whitelisted origins: `http://localhost:5000` and `http://localhost:3000`. Only `GET` methods are allowed.

**Router:** Routes are registered without a `/api` prefix.

---

### Frontend (`src/react`)

**Stack:** Next.js 16 (React 19), TypeScript (strict mode), Tailwind CSS v4, shadcn/ui primitives, `@base-ui/react` for accessible components.

**Styling:** Dark-only color scheme (`#050505` background) with glassmorphism surfaces (`oklch` alpha layers), hairline borders, and a cyan-to-indigo gradient accent. Cards use subtle hover transitions and a `backdrop-filter: blur` glass effect.

**Component hierarchy:**

```
Page (app/page.tsx)
├── DateNavigation (offset-based, ±7 days, arrow buttons)
├── LeagueAccordion[] (collapsible per-division)
│   └── MatchCard[] (team names, VS badge, expand/collapse)
│       └── AnalyticsPanel (pill-tab switcher)
│           ├── OddsTab (flattened market tree → grouped offer rows)
│           ├── StatsTab (season avg, location avg, predicted, actual)
│           └── H2HTab (standings table, form badges, match history, record)
└── Footer
```

**Key files:**

| File | Purpose |
|---|---|
| `app/page.tsx` | Main page with schedule fetching, lazy analysis loading, and league rendering |
| `app/layout.tsx` | Root layout with Geist font, metadata, viewport, and Vercel Analytics |
| `lib/betting-data.ts` | API client, type definitions, snake→camel mapping, market flattening, outcome evaluation |
| `hooks/use-fetch-analysis.ts` | Hook that lazily fetches analysis for a given fixture ID |
| `components/betting/date-navigation.tsx` | Previous/next day navigation arrows with relative labels |
| `components/betting/league-accordion.tsx` | Collapsible league section with flag and match count |
| `components/betting/match-card.tsx` | Expandable match card with relative date badge |
| `components/betting/analytics-panel.tsx` | Tabbed panel (Odds / Stats / H2H) |
| `components/betting/primitives.tsx` | Shared UI primitives: GlassCard, PillTabs, FormBadge, FormRow, SectionTitle |
| `components/betting/tabs/odds-tab.tsx` | Renders grouped market sections with predicted probabilities |
| `components/betting/tabs/stats-tab.tsx` | Team statistics comparison tables |
| `components/betting/tabs/h2h-tab.tsx` | Head-to-head standings, form rows, match history |
| `components/ui/button.tsx` | Base button component |

**Data fetching:**
- On mount, `fetchSchedule(targetDate)` calls `GET /schedule?target_date=...` and maps the response to `League[]` via `mapScheduleToLeagues()`.
- When a match card is expanded, `useFetchAnalysis(fixtureId)` lazily calls `GET /fixtures/{id}/analysis`. The raw snake_case response is transformed to camelCase and merged into the leagues state.
- The hook cancels stale requests on unmount to avoid race conditions.

**Market rendering:** The prediction payload's nested market object is flattened to a key-value dict via recursive `flattenMarkets()`, then grouped by category using heuristic `deriveCategory()` and `deriveLabel()` functions. Offer lines display predicted probability (0–100%), bookmaker odds where available (1X2 only), and result status (`won`/`lost`) for past fixtures.

**TypeScript:** `strict: true` in `tsconfig.json`. All API response shapes are defined as interfaces with nullable fields. The `Match` and `League` types use `satisfies` for structural validation.

---

## Environment Variables

| Variable | Default | Scope | Source | Description |
|---|---|---|---|---|
| `DATABASE_URL` | - | Python | `.env` | PostgreSQL connection string. **Required** - raises error if unset. |
| `API_KEY` | `change-me` | Python | `.env` | API key for FastAPI endpoints |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | React | `src/react/.env.local` | FastAPI base URL |
| `NEXT_PUBLIC_API_KEY` | `change-me` | React | `src/react/.env.local` | API key for frontend requests |