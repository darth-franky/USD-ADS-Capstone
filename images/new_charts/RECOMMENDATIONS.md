# Proposed new figures for the capstone article

Four charts built from `data/results/modeling/*.csv`. They are intended to move the
article from **6 figures / 13 numbered tables** toward the balance of the circulated
exemplar (10 figures / 4 tables). Adopting all four, with the deletions recommended
below, gives **10 figures / 9 numbered tables**.

Nothing here edits `USD_Capstone_Week_6_Group_1.docx`. These are PNGs plus this note.

---

## Build and provenance

| | |
|---|---|
| Generator | `images/new_charts/build_new_charts.py` (run from the repo root) |
| Inputs | `data/results/modeling/{model_scores,seasonal_scores,high_demand_scores,validation_scores}.csv` |
| Size | 3.15 in wide — the single-column width already used by Figures 1–6 |
| Resolution | **350 dpi**, matching `code_library/build_article.py`. The brief asked for 300; 350 is the house pipeline's value and exceeds the print requirement, so the new figures and the existing six stay identical. Change `DPI` in the script if you want exactly 300. |
| Type | DejaVu Sans, 7.5 pt body / 8.5 pt panel titles / 7.25 pt ticks / 7 pt legend — the existing `plt.rcParams` block, copied verbatim |
| Chrome | `#D9E1E8` hairline grid behind the marks, no top or right spine, frameless legend above the axes — all house style |

Every plotted value is read from the CSVs at run time; no number is transcribed by hand.
A verification pass rebuilt each figure, read the values back out of the matplotlib
artists (bar heights, scatter offsets, line endpoints, annotation strings), and compared
them to the CSVs re-read independently: **119 / 119 checks passed**, and every value also
matches the corresponding published table cell exactly.

### One palette change, and why

Series colors are the article's own: `#0072B2` blue (the random forest, as in Figures 5
and 6), `#A9541E` orange, `#72508C` violet. The data-viz skill's `validate_palette.js`
rejected the house teal `#007F63` for gradient boosting — it sits **14.3 OKLab units from
the house blue, below the 15-unit normal-vision floor**, so the two series are hard to tell
apart even with full color vision. It is replaced by `#1B6B33`, a darker green of the same
family, at 19.4 units. The four-model set then passes every check (lightness band, chroma
floor, CVD separation, normal-vision floor, contrast vs. surface). The light/dark blue
pair used for the two-condition charts (`#7FB8DC` / `#0072B2`) passes the ordinal check.

---

## Figure 5 (new) — replaces Table 4

**File:** `validation_mae_by_configuration.png`
**Replaces:** Table 4, *Hyperparameter Comparison Across Validation Years*
**Table disposition: DELETE Table 4.** Its three columns are a subset of Table B2 — every
one of its six mean values already appears in Table B2's `Mean` column. Deleting it loses
no number from the article. Table B2 stays in Appendix B as the exact-value reference.
**Placement:** § 5.3.2 Models and Selection, where Table 4 sits now.

> **Figure 5**
> *Annual Validation MAE by Model Configuration*
>
> *Note.* Each row is one candidate configuration. Open circles are the hourly mean
> absolute errors for the three chronological validation years (2022–2024) and the filled
> diamond is the three-year mean; the connecting line spans the best and worst year. An
> asterisk marks the configuration selected within each model family. The random forest
> with a minimum leaf size of 5, shown in blue, had the lowest mean validation MAE
> (1,133.2 MWh) and was the selected model. The weekly naive baseline is omitted from the
> plotted range; its mean validation MAE was 1,789.4 MWh. The horizontal axis does not
> begin at zero. Full values appear in Table B2.

Why a dot plot rather than the line or slope chart first suggested: six configurations
across three years is seven overlapping lines inside a 150 MWh band, which reads as
spaghetti. The dot plot shows the same two things the selection rule actually depends on —
each configuration's level and its year-to-year spread — and it sorts the rows by the
selection criterion, so the chart *is* the argument for the choice. A dot plot also does
not imply a zero baseline, which matters because the axis is truncated.

---

## Figure 6 (new) — supplements Table 5

**File:** `model_error_train_vs_2025.png`
**Supplements:** Table 5, *Aligned Training and 2025 Assessment Errors* (renumbered **Table 4**)
**Table disposition: KEEP.** This is the article's primary results table and a reader will
cite exact MAE/RMSE/MAPE from it; 24 values cannot be read off a dumbbell. The figure
carries the *shape* of the result — the generalization gap — which the table buries.
**Placement:** § 6.1, immediately after the paragraph that introduces the table.

> **Figure 6**
> *Apparent Training Error and 2025 Assessment Error by Model*
>
> *Note.* Each dumbbell connects a model's apparent (in-sample) training error to its error
> on the held-out 2025 assessment year. The three metrics occupy separate panels because
> MAE and RMSE are in megawatt-hours while MAPE is a percentage; they are not plotted on a
> shared axis. The random forest's MAE rises from 482 MWh in training to 1,066 MWh in
> assessment, the largest generalization gap in the set, while the weekly naive and ridge
> models score slightly *better* in 2025 than in training. Ranking is stable under MAE and
> MAPE, but under RMSE the ridge model edges ahead of the random forest (1,532.8 vs.
> 1,548.7 MWh), indicating a more heavily tailed forest error distribution. n = 52,501
> training hours and 8,711 assessment hours.

---

## Figure 7 (new) — replaces Table 6 and Table C2

**File:** `peak_error_high_demand_days.png`
**Replaces:** Table 6, *Daily Peak Errors in the 2025 Assessment*, and Table C2, *Daily Peak
Errors on the 20 High-Demand Assessment Days*
**Table disposition: DELETE both.** The figure puts the two side by side, which is the
comparison neither table can make on its own, and it is the article's headline finding.
The timing columns are the only values not encoded in the marks, so they are carried in
the *Note* — nothing is lost.
**Placement:** § 6.1, where Table 6 sits now. This is the strongest of the four charts and
it is the direct evidence for § 7.3, *Concentration of Peak-Demand Error*.

> **Figure 7**
> *Daily Peak Error on All Assessment Days Versus the 20 High-Demand Days*
>
> *Note.* Panel A compares each model's daily peak magnitude error across all 362 complete
> days of the 2025 assessment year with its error on the 20 highest-demand days, defined by
> an observed daily peak above 38,752 MWh. Panel B gives the mean signed peak bias on those
> same 20 days; every value is negative, so every model underpredicts the peak when demand
> is highest. The selected random forest underpredicts by 2,379 MWh on average. Peak
> *timing*, by contrast, improves on high-demand days: mean absolute timing error falls
> from 2.68, 2.06, 2.04, and 2.13 hr across all days to 0.40, 0.35, 0.50, and 0.50 hr on
> the 20 high-demand days, for the weekly naive, ridge, random forest, and gradient
> boosting models respectively.

---

## Figure 10 (new) — replaces Table C1

**File:** `seasonal_mae_by_model.png`
**Replaces:** Table C1, *2025 Hourly MAE by Season (MWh)*
**Table disposition: DELETE Table C1.** It is supplemental, and its 16 values exist only to
show a seasonal pattern that the grouped bars show better. The hour counts are the one
piece of information the bars do not encode, so they move into the *Note*.
**Placement:** Appendix C, where Table C1 sits now. If you would rather strengthen the
Results section than the appendix, this chart also works in § 6.1 after Figure 7 — it is
substantive enough — but that is a structural change, not a swap.

> **Figure 10**
> *2025 Hourly MAE by Season and Model*
>
> *Note.* Mean absolute error on the held-out 2025 assessment year, split by season. Hours
> per season: winter 2,160, spring 2,183, summer 2,207, and autumn 2,161. The weekly naive
> baseline degrades sharply in summer (2,212 MWh), when the evening air-conditioning peak
> makes the prior week a poor guide. Among the learned models, gradient boosting is the
> most accurate in winter, the random forest in spring and autumn, and ridge in summer, so
> the selected random forest is not the best model in every season.

---

## Resulting numbering

Figure numbers follow document order, so the two existing Results figures shift.

| New | Was | Where |
|---|---|---|
| Figures 1–3 | unchanged | § 4.2 |
| Figure 4 | unchanged | § 5 (pipeline) |
| **Figure 5** | *new* | § 5.3.2 — validation by configuration |
| **Figure 6** | *new* | § 6.1 — training vs. 2025 error |
| **Figure 7** | *new* | § 6.1 — peak error, all days vs. high-demand days |
| Figure 8 | Figure 5 | § 6.1 — highest-demand day |
| Figure 9 | Figure 6 | § 6.2 — reliance and sensitivity |
| **Figure 10** | *new* | Appendix C — seasonal MAE |

| New | Was | |
|---|---|---|
| Tables 1–3 | unchanged | |
| — | Table 4 | **deleted** (subsumed by Table B2 and Figure 5) |
| Table 4 | Table 5 | kept, supplemented by Figure 6 |
| — | Table 6 | **deleted** (Figure 7) |
| Table A1, B1, B2 | unchanged | |
| — | Table C1 | **deleted** (Figure 10) |
| — | Table C2 | **deleted** (Figure 7) |
| Table C1 | Table C3 | |
| Table C2 | Table C4 | |

Cross-references needing an edit if all four are adopted: the § 6.1 sentences that open
"Table 6 distinguishes daily peak magnitude…", the Appendix C lead-ins for C1 and C2, the
§ 5.3.2 text around Table 4, and any in-text mention of Figures 5 and 6.

---

## What was deliberately **not** converted

**Table 1 (Variables), Table 2 (Data Quality Audit and Treatment), Table 3 (Engineered
Feature Groups), Table A1 (Model Predictor Dictionary).** Reference material with text in
the cells, not numeric comparisons. Readers look values *up* in these. They stay tables.

**Table B1 (Training and Assessment Partitions).** Partition counts — a lookup table by
definition, and three of its five columns are dates.

**Table B2 (Hourly MAE by Configuration and Validation Year).** Kept as the exact-value
reference behind Figure 5. Converting *both* B2 and Table 4 would delete the only place the
21 individual year-by-configuration values appear.

**Table C3 and Table C4 (supplemental audit and EIA comparison).** These were examined
closely and rejected, not overlooked. A chart would place the EIA published forecast
beside the project's models on a shared axis, and that visual framing asserts a
comparability the article explicitly disclaims: the two are scored on different row counts
(8,663 vs. 8,711 hours), and `protocol.json` records that the EIA forecast "has a different
publication schedule and is included only to provide context." The contrast is real and
striking — the EIA forecast is far worse hourly (2,096 vs. ~1,060 MWh) yet far better on
peaks (635 vs. ~1,400 MWh, with almost no high-demand bias) — but bars on one axis would
overstate how directly those numbers can be read against each other, and the caveat is too
long to carry in a *Note*. A table with its surrounding prose handles the qualification
better than a chart can.

**Table 5 itself.** Charted as a supplement, not a replacement — see Figure 6 above.

---

## Known trade-offs

- **Figure 5's axis is truncated** (1,100–1,250 MWh). Unavoidable: the six learned
  configurations differ by about 110 MWh. The *Note* says so, and the dot plot form was
  chosen partly because dots, unlike bars, carry no zero-baseline implication.
- **Figure 5 omits the weekly naive baseline.** At 1,789.4 MWh it would compress the six
  plotted configurations into the left fifth of the axis. Its value is stated in the *Note*,
  and the baseline comparison is made in Figures 6, 7, and 10.
- **Figure 6 has three panels that largely agree.** That redundancy is informative here —
  it shows the conclusion does not depend on the metric — and it is also where the one
  disagreement (ridge vs. forest under RMSE) becomes visible.
- **Season labels use "Autumn"**, matching `seasonal_scores.csv` and Table C1. Note that
  `app.py` uses "Fall" for the same season, as does Figure 2; `REVIEW_jun_deliverables.md`
  already flags this inconsistency. The figure follows the article.
- `matplotlib` was absent from `.venv` though it is declared in
  `requirements-modeling.txt`; it was installed to build these.
