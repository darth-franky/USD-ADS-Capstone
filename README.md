# California Peak Demand Planner — USD ADS-599 Capstone, Group 1

Historical **day-ahead hourly electricity-demand forecasting** for the California Independent System Operator (CISO) balancing-authority footprint, using U.S. EIA Form EIA-930 published data for 2019–2025.

**Team:** Franky Hernandez, Jun Sik Ryu, and Nikita Rogers — MS in Applied Data Science, University of San Diego.

## Live application

**<https://usd-ads-capstone-8eelmgypkksjx8dtqf9f45.streamlit.app/>**

The California Peak Demand Planner is a Streamlit explorer for the retrospective 2025 evaluation. It reads the recorded forecasts in `outputs/week5/`. It does not retrain models, ingest live data, or issue operational forecasts. Use it to:

- compare four models with observed demand on any 2025 Pacific operating day;
- review daily peak magnitude and timing errors for a chosen model;
- list the high-demand days and the largest peak misses; and
- download the hourly records for a selected day.

## Results at a glance

| Model | 2025 hourly MAE (MWh) | 2025 daily peak MAE (MWh) |
| --- | ---: | ---: |
| Weekly seasonal naive | 1,567.4 | 2,047.6 |
| Ridge | 1,126.5 | 1,321.4 |
| Random forest (selected) | 1,066.1 | 1,399.2 |
| Gradient boosting | 1,059.1 | 1,401.4 |

Random forest was selected by mean 2022–2024 validation MAE, not by the 2025 ranking. On the 20 highest-demand days of 2025 it underpredicted the daily peak by 2,379 MWh on average. The 2025 year had been explored earlier in the project, so these results are a retrospective assessment and not an untouched holdout. They are historical back-test evidence, not a basis for operational use.

## Run the application locally

Use Python 3.11 or later, from the **repository root**:

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

The application needs only the committed files in `outputs/week5/`.

## Reproduce the analysis

Run from the repository root with the virtual environment active:

```bash
python -m pip install -r requirements-modeling.txt
python scripts/build_week5_models.py        # annual validation and the 2025 assessment
python scripts/check_week5_sensitivity.py   # alternate target-eligibility rules
python scripts/audit_week5_models.py        # stronger baseline and 2-hour buffer refits
python -m unittest discover -s tests -v
```

These commands use the versioned feature dataset, `data/processed/ciso_day_ahead_features_2019_2025.csv`, so the recorded results can be replayed. An independent rerun with Python 3.12.14 and scikit-learn 1.8.0 reproduced the 2025 predictions to within 0.000001 MWh. The version ranges in `requirements.txt` are not an exact environment lock; record a `pip freeze` snapshot after a successful rerun if you need one.

To rebuild the dataset from the EIA source workbook:

```bash
python scripts/download_eia930_workbook.py
python scripts/build_week4_analysis.py
```

A new EIA download may include source revisions. That changes the input hash recorded in `outputs/week5/protocol.json`, and the source check in the tests will then fail by design. The integration tests also **fail, rather than silently skip**, if the feature CSV is missing.

To export the six article figures as PNG files:

```bash
python scripts/build_week5_article.py --figures-dir /tmp/capstone-figures
```

## Repository layout

| Path | Contents |
| --- | --- |
| `app.py` | Streamlit application. |
| `scripts/` | EIA download, data audit and feature build, modeling, sensitivity checks, post hoc audit, and the figure builder. |
| `tests/` | Daylight-saving and cutoff unit tests, plus checks of the recorded results. |
| `data/raw/`, `data/processed/` | EIA-930 CISO workbook, cleaned hourly series, and the day-ahead feature dataset. |
| `outputs/week4/` | Exploratory data analysis summary, tables, and figures. |
| `outputs/week5/` | Recorded forecasts, scores, protocol, and audit comparisons; see its [guide](outputs/week5/README.md). |
| `docs/week5/` | [Modeling review guide](docs/week5/README.md) and figure notes. |
| `USD_Capstone_Week_6_Group_1.docx` | Current article draft. |

Earlier milestone drafts are kept locally by the team and are not versioned in this repository.

## Forecast-time design

The intended prediction batch contains all hours for the **next Pacific operating date**, with issuance at **12:00 p.m. Pacific on the preceding day**. Timezone-aware cutoff construction preserves noon across daylight-saving transitions. Baseline historical predictors include 48-hour and 168-hour hourly lags plus calendar and pre-issuance historical summary features. Audit and target-quality flags dependent on target outcomes **must not** be model predictors.

The Week 5 experiment uses expanding annual validation in 2022–2024 and a retrospective 2025 assessment. Training uses eligible observed targets from dates whose last hour precedes the first assessment day's issuance cutoff. The original experiment uses current-vintage records and zero reporting delay. The supplemental analysis applies a two-hour buffer to raw in-range history. Both runs use current-vintage EIA values, and 2025 was already explored earlier in the project.

## Optional EIA API comparison

`scripts/download_eia930.py` provides an optional newline-delimited JSON API extraction. **It is not used for the Week 4 reported dataset.** EIA API `period` fields and workbook UTC hour-ending fields may not share the same interpretation. Reconcile their hourly timestamp conventions and coverage before substituting API data; do not silently treat the two files as identical.

## Data-quality conventions

The canonical pipeline keeps all UTC hourly positions and preserves raw, EIA-imputed, adjusted, cleaned, and quality-flag fields. The author's 60%-of-both-neighbors downward-discontinuity test is a **heuristic**, not a validated industry rule. Its effect should be sensitivity-tested against retaining original flagged values in a later model-evaluation milestone. Exclude missing or anomalous raw target observations from supervised evaluation, even when a continuity-filled value exists for history features.
