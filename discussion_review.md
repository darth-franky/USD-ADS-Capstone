# Week 6 discussion — first-pass review draft

Updated November 28, 2026; rebased onto Jun’s SOLES-completed main commit `07325f6`. This is proposed manuscript text for Jun's review, then Franky's review and final team review. It is not merged, approved, or submitted. Current Canvas rubric and instructor feedback could not be checked because the course session requires sign-in. Integrate into the cumulative article only after those requirements are checked.

## Discussion

### Interpretation of the forecasting results

The historical experiment supports the value of combining recent demand information with calendar features for day-ahead hourly demand forecasting in the CISO balancing-authority footprint. Random forest, selected using mean validation MAE across 2022–2024, achieved a retrospective 2025 hourly MAE of 1,066.1 MWh compared with 1,567.4 MWh for the weekly seasonal-naive baseline. This corresponds to an approximately 32.0% reduction in average absolute error. This improvement establishes predictive value relative to that particular baseline; it does not establish operational savings, reduced emissions, or improved grid reliability, which were not measured.

The selection procedure matters to the interpretation. Random forest's mean validation MAE was 1,133.2 MWh, compared with 1,143.9 MWh for gradient boosting and 1,239.4 MWh for Ridge. Although gradient boosting achieved a slightly lower 2025 MAE of 1,059.1 MWh, choosing it on that basis would use the assessment period to revise the original selection. We therefore retain random forest as the selected model and report the alternatives transparently. Because 2025 was already examined during earlier exploratory work, these results are a retrospective assessment rather than evidence from an untouched holdout.

The supplementary audit also shows why baseline strength matters. Averaging the 48-, 168-, and 336-hour lags reduced 2025 MAE to 1,305.2 MWh, substantially improving on the weekly-naive benchmark. A post hoc boosting refit with a two-hour reporting buffer achieved 1,064.0 MWh, and a refit adding longer-lag, recent-change, and forecast-lead features achieved 1,019.8 MWh. These results suggest useful candidates for a future experiment. They do not retrospectively replace the original model-selection protocol or demonstrate prospective superiority.

### Average accuracy and peak-demand usefulness

Hourly MAE does not capture all requirements of a planning tool. Across 362 complete 2025 days, Ridge had lower daily-peak magnitude MAE (1,321.4 MWh) than random forest (1,399.2 MWh), despite its higher hourly MAE. Model preference can therefore change when the operational objective changes. A planner concerned primarily with peak magnitude should evaluate that objective explicitly instead of assuming the best hourly model is also the best peak model.

The 20 high-demand days in the recorded evaluation reveal a more serious limitation. Random forest's peak MAE was 3,415.0 MWh and its mean peak error was approximately −2,378.8 MWh, indicating systematic underprediction in this subset. The enhanced post hoc boosting candidate reduced high-demand peak MAE to 3,079.0 MWh but retained a mean peak error of approximately −2,317.7 MWh. Improved average accuracy therefore did not remove the high-demand weakness. Before operational use, evaluation should include the consequences of underprediction, calibrated uncertainty, and performance during unusually demanding conditions.

The EIA published forecast comparison adds context but is not a controlled contest. Its publication timing differs from the project's noon-Pacific issuance design. On matched rows, the recorded EIA forecast had higher hourly MAE but substantially lower peak errors. This reinforces the distinction between forecasting objectives while leaving differences in available information and publication time unresolved. It would be inappropriate to claim that the project universally outperforms an operational forecast.

### Limitations and responsible use

The analysis uses current-vintage EIA records rather than archived snapshots of exactly what was available at each historical issuance time. The original experiment assumed zero reporting delay; the supplementary audit imposed a two-hour buffer. That buffer is a sensitivity analysis, not proof that every historical value was available on schedule. Revisions and publication latency limit claims about achievable real-time performance.

The cleaning pipeline retains quality flags and excludes missing or anomalous raw targets from evaluation. This improves auditability but also means reported metrics describe eligible observations rather than every hour without exception. The downward-discontinuity rule is a project heuristic, not a validated industry standard. Any operational implementation would need a documented response to missing inputs and sensitivity checks for alternative quality-control choices.

The models rely on demand history and calendar information, without an explicit forecast-weather input. This restricts their ability to represent conditions that depart from historical demand patterns. Future work should assess weather forecasts that were genuinely available at issuance, rather than realized weather that would create look-ahead bias. The single balancing-authority footprint and limited historical evaluation also constrain generalization to other regions and future demand regimes.

The Streamlit tool currently explores recorded historical forecasts. It is not a live forecasting service, a dispatch recommendation, or a validated reliability system. Its most defensible use is to help reviewers inspect predictions, errors, and difficult days. Any later live version should expose data timestamps, input-quality warnings, model version, forecast horizon, and uncertainty, with human review before consequential decisions. These are proposed safeguards, not claims that all are implemented.

### Future work and conclusion

The next experiment should freeze candidate features, baselines, tuning choices, and evaluation objectives before collecting a new prospective assessment period. It should archive input vintages and issuance timestamps, test publication delays and missing-data fallbacks, and evaluate hourly error alongside peak magnitude, peak timing, and asymmetric underprediction costs. Weather-aware models, quantile forecasts, and the enhanced boosting candidate are reasonable options to test under that protocol. No new experiment is claimed in this draft.

Overall, the project demonstrates reproducible retrospective improvement over a weekly seasonal baseline and provides a historical interface for examining forecast behavior. Its practical contribution is a transparent comparison and an auditable starting point for further development. Peak underprediction, prior exposure to the assessment year, and data-vintage uncertainty remain material limits on operational conclusions.

## Evidence map and review checklist (not manuscript text)

- Selection and validation: `outputs/week5/selection.json`.
- Hourly and daily-peak metrics: `outputs/week5/model_scores.csv`.
- High-demand metrics: `outputs/week5/high_demand_scores.csv`.
- Supplemental comparisons: `outputs/week5/modeling_audit_scores.csv` and `docs/week5/README.md`.
- Source/protocol limitations: repository `README.md` and `outputs/week5/README.md`.
- Check the actual Week 6 rubric and fresh instructor feedback before labeling the milestone complete.
- Jun: check scientific interpretation and missing limitations. Franky: integrate approved text into the cumulative article, align terminology, tables and existing bibliography. All authors: review the final rendered PDF.
- Preserve existing source citations when integrating; add verified primary references where the rubric requires external context. This draft adds no unverified literature claims.
- Do not merge branches or submit a team deliverable without the team's coordination. This file is a separate review contribution.

## AI assistance disclosure for review

ChatGPT drafted this proposed discussion and evidence checklist using the repository's existing documentation and recorded metrics. No new model training or human review was performed for this draft. The authors must verify and revise the text, confirm understanding, and incorporate an acknowledgment that meets the course's current AI disclosure requirements before submission. Human approval is pending.
