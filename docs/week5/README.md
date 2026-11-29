# Week 5 capstone review

- [Current manuscript on main](../../USD_Capstone_Week_6_Group_1.docx)
- [Recorded forecasts, results, and supplemental comparisons](../../outputs/week5/README.md)

## Reproduce the analysis

Use Python 3.11 or later. Run from the repository root with a virtual environment active. Use the versioned [CISO feature data](../../data/processed/ciso_day_ahead_features_2019_2025.csv) for an exact replay. A new EIA download may incorporate source revisions and change the input hash.

```bash
python -m pip install -r requirements-modeling.txt
python scripts/audit_week5_models.py
python -m unittest discover -s tests -v
```

This uses the recorded predictions and fold configuration. To rerun original training, execute `python scripts/build_week5_models.py` and `python scripts/check_week5_sensitivity.py` before the audit. The original protocol selects random forest by mean 2022–2024 validation MAE. `streamlit run app.py` opens the historical forecast explorer.

The independent rerun used Python 3.12.14, NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0, SciPy 1.18.1, and joblib 1.5.3. Its 2025 predictions agreed with the recorded values within 0.000001 MWh. The Streamlit explorer was smoke-tested with version 1.67.0 on a high-demand day and a day with missing targets.

## Page 12 audit evidence

[`modeling_audit_scores.csv`](../../outputs/week5/modeling_audit_scores.csv) contains the buffered boosting refits, three-lag baseline, peak-day metrics, and common-row EIA comparison. [`modeling_audit.json`](../../outputs/week5/modeling_audit.json) contains the paired error intervals, the two-hour buffer, and the peak figure date.

The buffered refit with the original features has 2025 MAE of 1,064.0 MWh. The refit with a 336-hour lag, a recent 24-hour change, and forecast lead has 2025 MAE of 1,019.8 MWh and mean 2022–2024 validation MAE of 1,101.5 MWh. The comparison uses the same retrospective eligibility mask. The EIA forecast has a different publication schedule and serves as external context. The post hoc refits leave the original random-forest selection in place.

## Reproduce the six manuscript figures

```bash
python scripts/build_week5_article.py --figures-dir /tmp/week5-figures
```

This uses the same plotting function that drew the figures embedded in the Word draft. It only exports PNGs and requires no Word template.

| Figure | Export | Data or method |
| --- | --- | --- |
| 1 | `daily.png` | Daily peak and centered 30-day average of daily mean CISO demand. |
| 2 | `season.png` | Seasonal mean demand by Pacific hour ending. |
| 3 | `heatmap.png` | Mean demand by month and Pacific hour ending. |
| 4 | `pipeline.png` | Project workflow drawn by the article builder. |
| 5 | `peak.png` | Observed and random-forest predictions from `test_predictions.csv` on the 2025 peak day, plus the 48-, 168-, and 336-hour lag average. |
| 6 | `explain.png` | Grouped permutation results and local group replacement at the peak hour from `grouped_permutation.csv` and `local_sensitivity.csv`. |

For a separate template-based article build, run `python scripts/build_week5_article.py --template "/path/to/ADS Capstone Article Template.docx"`. This generates a draft under `docs/week5/`. That build also reads the Week 4 Draft 3 manuscript and the course template, which are kept locally and are not versioned; the figure export above does not need them. The manuscript linked above includes subsequent Word edits.

## Final team review

Assign one team member to approve the final DOCX and PDF after all three authors review the article. Compare the two-column reading order, page breaks, fonts, APA citations and references, figure labels and source notes, table values, and blue milestone text. Confirm the LLM acknowledgment reflects each author's actual use and validation. Re-render and inspect the PDF after the last DOCX edit.
