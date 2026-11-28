# Week 6 discussion — first-pass review draft

Updated November 28, 2026; rebased onto Jun’s SOLES-completed main commit `07325f6`. This is proposed manuscript text for Jun's review, then Franky's review and final team review. It is not merged, approved, or submitted. Canvas Week 6 rubric and Week 4 instructor feedback checked November 28, 2026. Added text is blue in the DOCX, preserving Jun’s two-column source. This remains a review draft: author validation, a verified accessible running artifact, and final PDF quality control are required before team submission.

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

### End-user artifact and workflow

The California Peak Demand Planner is a Streamlit historical evaluation explorer for electricity planning analysts and learners. Its source is app.py in the team repository, https://github.com/darth-franky/USD-ADS-Capstone. It reads recorded 2025 predictions and evaluation tables rather than generating a new live forecast. From the repository root, the documented Python environment and generated modeling outputs are prerequisites; launch the interface with “streamlit run app.py”. A publicly accessible running deployment has not yet been verified for this review draft. The repository link provides source access and must not be represented as a hosted application link.

The operating-date selector lets an analyst investigate a specific historical day. A model multiselect defaults to the weekly-naive baseline and the validation-selected model, making the comparison interpretable against a simple reference. The hourly line chart shows observed demand alongside selected predictions with Pacific hour-ending labels and MWh units. Three summary cards show the observed daily maximum, the selected model’s predicted maximum, and their absolute difference; the interface also reports the respective peak times. These controls support the concrete task of finding when a model misses the size or timing of peak demand, without implying that the display recommends a dispatch action.

The full-year metrics and limitations panel provides aggregate model comparisons, high-demand-day diagnostics, and available supplemental reporting-delay comparisons. An observation panel exposes timestamped actuals and forecasts, and a CSV download supports further investigation of the chosen day. Missing or excluded observations trigger a warning and suppress daily-peak error because the actual maximum may be unobserved. This treatment connects the interface to the pipeline’s eligibility rules instead of presenting incomplete days as equally reliable evaluations.

Usability remains limited: users must install dependencies and obtain generated outputs unless a deployment is provided; the model selector changes plotted comparisons while the peak cards remain tied to the validation-selected model; and the interface lacks live-data ingestion, calibrated forecast intervals, and validated operational decision thresholds. No formal user study or accessibility test is claimed. A release review should test instructions with a fresh user and explicitly verify peak-day interpretation, missing-day warnings, downloadable values, and daylight-saving-day labels before publishing an accessible artifact URL.

### Conclusion

The evidence supports the hypothesis that demand-history and calendar features improve retrospective hourly and daily-peak-magnitude accuracy relative to weekly persistence. The validation-selected random forest lowered 2025 hourly MAE from 1,567.4 to 1,066.1 MWh, approximately 32.0%, and daily-peak MAE from about 2,048 to 1,399 MWh. The additional question of ensemble superiority over regularized linear regression has a mixed answer: random forest improves hourly accuracy, while Ridge has lower daily-peak MAE, approximately 1,321 MWh. Thus, the preferred model depends on the decision objective.

For planning analysts and learners, the practical contribution is a reproducible comparison and a historical interface for inspecting difficult forecast days. It does not establish prospective performance or operational savings. Systematic underprediction on the highest-demand days, prior exploration of 2025, and uncertainty about historical data availability prevent a stronger readiness claim. The appropriate decision is to use this version for diagnostic review and to require prospective, objective-specific evaluation before relying on it for consequential planning.

### Recommended next steps

Priority 1 — Complete the reviewable artifact and publication package (high feasibility; immediate usability impact). Verify a running link accessible to the instructor, document setup and data prerequisites, and check that the plotted model selection and peak-card labels cannot be confused. Have Jun review the scientific interpretation, Franky review the cumulative integration, and one designated team member check the final two-column PDF, citations, figures, and blue additions. These are release tasks, not completed deployment or author-approval claims.

Priority 2 — Freeze a prospective evaluation protocol and archive input vintages (moderate feasibility; high evidential impact). Predefine candidate features, baselines, tuning, issuance times, and error objectives before observing a new period. Preserve the data snapshots actually available at issuance and test reporting delays and missing-input fallbacks. This directly addresses the current inability to infer real-time performance from revised records and a previously explored assessment year.

Priority 3 — Target peak underprediction (moderate feasibility; high potential planning impact). Compare forecast-weather inputs available at issuance, quantile forecasts, and the enhanced boosting candidate under the frozen protocol. Evaluate high-demand peak magnitude, peak timing, interval coverage, and asymmetric underprediction costs alongside hourly MAE. These experiments should determine whether improvement in average accuracy also reduces the costly errors that matter to planners; none is claimed as newly performed here.

Priority 4 — Validate usability and monitored deployment (dependent on the earlier priorities; high operational impact). Ask representative users to interpret normal, high-demand, incomplete, and daylight-saving days; record task success and misunderstandings. A future live release should show data freshness, model version, forecast horizon, quality alerts, and uncertainty, with documented fallback behavior and human review. Monitor input drift and peak-error patterns after release and define review or retraining triggers from the prospective evidence rather than inventing thresholds now.

## Evidence map and review checklist (not manuscript text)

- Selection and validation: `outputs/week5/selection.json`.
- Hourly and daily-peak metrics: `outputs/week5/model_scores.csv`.
- High-demand metrics: `outputs/week5/high_demand_scores.csv`.
- Supplemental comparisons: `outputs/week5/modeling_audit_scores.csv` and `docs/week5/README.md`.
- Source/protocol limitations: repository `README.md` and `outputs/week5/README.md`.
- Canvas rubric checked November 28: Discussion, Conclusion, Recommended Next Steps, End-User Artifact, Acknowledgments, and professional writing. New manuscript text must be blue. A verified accessible running artifact link remains a release blocker.
- Week 4 feedback calls for preserving the two-column template, consistent APA and figure attribution, and a single final quality-control owner. Original Jun source is preserved; team approval is pending.
- Jun: check scientific interpretation and missing limitations. Franky: integrate approved text into the cumulative article, align terminology, tables and existing bibliography. All authors: review the final rendered PDF.
- Preserve existing source citations when integrating; add verified primary references where the rubric requires external context. This draft adds no unverified literature claims.
- Do not merge branches or submit a team deliverable without the team's coordination. This file is a separate review contribution.

## AI assistance disclosure for review

ChatGPT drafted this proposed discussion and evidence checklist using the repository's existing documentation and recorded metrics. No new model training or human review was performed for this draft. The authors must verify and revise the text, confirm understanding, and incorporate an acknowledgment that meets the course's current AI disclosure requirements before submission. Human approval is pending.
