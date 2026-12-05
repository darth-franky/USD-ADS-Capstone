# California Peak Demand Planner

**University of San Diego | MS in Applied Data Science | ADS-599 Capstone | Group 1**

Franky Hernandez · Jun Sik Ryu · Nikita Rogers

[Research notebook](capstone_white_paper.ipynb) | [Live Streamlit explorer](https://usd-ads-capstone-8eelmgypkksjx8dtqf9f45.streamlit.app/) | [Modeling guide](other_material/modeling_guide/README.md) | [Recorded results](data/results/modeling/README.md)

## Overview

This project investigates historical day-ahead hourly electricity-demand forecasting for the California Independent System Operator (CISO) balancing-authority footprint using U.S. Energy Information Administration (EIA) Form EIA-930 data from 2019–2025. Accurate forecasts of hourly demand and daily peaks can inform electricity planning. We compare a weekly seasonal-naive baseline, ridge regression, random forest, and histogram gradient boosting, with an emphasis on forecast-time feature availability and high-demand-day performance.

The interactive [California Peak Demand Planner](https://usd-ads-capstone-8eelmgypkksjx8dtqf9f45.streamlit.app/) displays recorded 2025 forecasts, daily peak magnitude and timing errors, high-demand days, and downloadable hourly records. It is a historical research demonstration, not a live forecasting or dispatch tool.

## Results at a glance

| Model | 2025 hourly MAE (MWh) | Daily peak MAE (MWh) | Peak timing MAE (hours) |
| --- | ---: | ---: | ---: |
| Weekly seasonal naive | 1,567.4 | 2,047.6 | 2.68 |
| Ridge | 1,126.5 | 1,321.4 | 2.06 |
| Random forest (validation-selected) | 1,066.1 | 1,399.2 | 2.04 |
| Gradient boosting | 1,059.1 | 1,401.4 | 2.13 |

The random forest reduced hourly MAE by approximately **32.0%** relative to the weekly baseline, across 8,711 eligible 2025 hours and 362 complete evaluation days. Selection was based on mean 2022–2024 annual validation MAE, not the 2025 ranking. On the 20 highest-demand days, the random forest underpredicted daily peaks by 2,379 MWh on average. A post hoc buffered boosting refit with additional features attained 1,019.8 MWh hourly MAE; this does not replace the original model selection.

![Historical peak forecast comparison](images/peak_forecast_comparison.png)

*Figure 1. Recorded peak-day forecast comparison. Source: Group 1 analysis of EIA-930 data.*

## Research workflow

1. Acquire the EIA-930 workbook and audit hourly coverage and target quality.
2. Construct calendar features and lagged demand features available before issuance.
3. Select models through expanding annual validation (2022–2024).
4. Assess recorded 2025 hourly and daily-peak performance, uncertainty, and sensitivity.
5. Communicate historical results through the notebook and Streamlit explorer.

## Repository navigation

The submission follows the course diagram: a main research notebook with separate code library, image, data, and other material folders. The application remains at the root; analysis paths are organized by research purpose.

```text
USD-ADS-Capstone/
├── capstone_white_paper.ipynb
├── code_library/       # notebooks, reusable scripts, tests/
├── images/             # canonical research figures
├── data/               # raw/, processed/, results/exploration/, results/modeling/
├── other_material/     # article/archive/, modeling_guide/, disclosures
├── app.py
├── requirements.txt
├── requirements-modeling.txt
└── README.md
```

Run `python other_material/check_images.py` from the repository root to verify the five canonical research figures.

| Path | Purpose |
| --- | --- |
| [`capstone_white_paper.ipynb`](capstone_white_paper.ipynb) | Main research notebook with linked sections and recorded results. |
| [`code_library/`](code_library/) | Data preparation, exploration, modeling notebooks and shared Python utilities. |
| [`images/`](images/) | Research figures, stored directly in the image folder. |
| [`other_material/`](other_material/) | Notebook dependencies and submission documentation. |
| [`app.py`](app.py) | Streamlit historical forecast explorer. |
| [`code_library/`](code_library/) | Data acquisition, data preparation, model fitting, sensitivity, audit, and article figures. |
| [`code_library/tests/`](code_library/code_library/tests/) | Pipeline and recorded-result validation. |
| [`data/raw/`](data/raw/) | Versioned EIA source workbook. |
| [`data/processed/`](data/processed/) | Cleaned hourly demand and engineered feature dataset. |
| [`data/results/exploration/`](data/results/exploration/) | Exploratory analysis tables and figures. |
| [`data/results/modeling/`](data/results/modeling/) | Forecasts, scores, configuration, and supplemental audits. |
| [`other_material/modeling_guide/`](other_material/modeling_guide/) | Technical modeling and reproduction guide. |


## Setup and local application

Use Python 3.11 or later and run commands from the repository root. Clone the repository, create a virtual environment, and activate it.

```bash
git clone https://github.com/darth-franky/USD-ADS-Capstone.git
cd USD-ADS-Capstone
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

The application reads committed results and does not retrain models.

### Open the research notebook

```bash
python -m pip install -r other_material/requirements-notebook.txt
python -m jupyter lab capstone_white_paper.ipynb
```

Run all cells from a fresh kernel. The notebook reads recorded outputs; it does not retrain models or overwrite existing files.

### Reproduce the modeling pipeline

```bash
python -m pip install -r requirements-modeling.txt
python code_library/train_models.py
python code_library/sensitivity_analysis.py
python code_library/audit_models.py
python -m unittest discover -s code_library/tests -v
```

The modeling pipeline uses the committed feature CSV. The prior team documentation records an independent rerun with Python 3.12.14 and scikit-learn 1.8.0 that reproduced 2025 predictions within 0.000001 MWh. Requirements are not a complete environment lock; capture `python -m pip freeze` after a verified run.

### Rebuild data from the source workbook (optional)

```bash
python code_library/download_eia930_workbook.py
python code_library/prepare_data.py
```

A fresh EIA download may include revisions and change the input hash in `data/results/modeling/protocol.json`; the source-check test then fails by design. Keep the committed data for exact replay. Missing feature data causes the integration code_library/tests to fail rather than silently skip. The optional `code_library/download_eia930.py` API extraction is not the canonical dataset; reconcile API and workbook hour conventions before substituting it.

### Export article figures

```bash
python code_library/build_article.py --figures-dir capstone-figures
```

## Forecast design and limitations

Forecasts target the next Pacific operating date, with issuance at noon Pacific on the preceding day. Timezone-aware cutoffs preserve noon across daylight-saving changes. The original experiment uses 48- and 168-hour lags, calendar features, and pre-issuance historical summaries. Target-derived audit and quality flags are not predictors. Eligible training targets precede the first assessment day's issuance cutoff.

All original results use current-vintage EIA data with zero reporting delay. The supplemental audit includes a two-hour buffer and stronger baseline. Since 2025 was explored earlier in the project, it is not a pristine holdout. The EIA published forecast has a different issuance schedule and is contextual rather than a like-for-like benchmark. The isolated downward-discontinuity rule is a heuristic, not a validated industry standard. The models are not validated for operational use.