# Recorded modeling experiment outputs

CSV and JSON files record the fixed-protocol historical modeling run. The selected model is determined by 2022–2024 validation scores. 2025 is retrospective assessment data with prior exploratory exposure.

Reproduce from the repository root with `python code_library/train_models.py`, `python code_library/sensitivity_analysis.py`, and `python code_library/audit_models.py`. Trained joblib objects are excluded. The checked-in predictions support the historical Streamlit explorer.

`modeling_audit_scores.csv` and `modeling_audit.json` record the supplemental comparisons. The three-lag baseline averages 48-, 168-, and 336-hour lags. The buffered refits use raw demand within the published CISO range and keep the original target eligibility and annual splits. The enhanced refit adds a 336-hour lag, recent demand change, and explicit forecast lead. The EIA forecast has a different publication schedule and is included only to provide context.

`peak_forecast_comparison.png` and `grouped_permutation_importance.png` are standalone audit previews generated from the team's EIA-930 data and model outputs. To reproduce the six figures embedded in the manuscript, follow the [modeling review guide](../../../other_material/modeling_guide/README.md).
