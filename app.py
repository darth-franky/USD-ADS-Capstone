"""ADS-599 historical CISO forecast evaluation explorer."""
from pathlib import Path
import json
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data' / 'results' / 'modeling'
MODELS = ['Weekly naive', 'Ridge', 'Random forest', 'Gradient boosting']
REQUIRED = ['test_predictions.csv', 'model_scores.csv', 'summary.json', 'high_demand_scores.csv']
st.set_page_config(page_title='California Peak Demand Planner', page_icon='⚡', layout='wide')
st.title('California Peak Demand Planner')
st.caption('University of San Diego | ADS-599 Group 1 | Franky Hernandez · Jun Sik Ryu · Nikita Rogers')
st.info('Historical 2025 evaluation only. This tool does not issue live forecasts or dispatch recommendations. Revised EIA records and the original zero-reporting-delay assumption limit operational interpretation.')

@st.cache_data
def load_results():
    p = pd.read_csv(DATA / 'test_predictions.csv', dtype={'operating_date': str})
    p['utc_time'] = pd.to_datetime(p['utc_time'], utc=True)
    p = p.sort_values('utc_time').reset_index(drop=True)
    if p.utc_time.duplicated().any():
        raise ValueError('Duplicate UTC timestamps in predictions.')
    p['Pacific hour ending'] = p.utc_time.dt.tz_convert('America/Los_Angeles').dt.strftime('%Y-%m-%d %H:%M %Z')
    # Use operating dates rather than the timestamp of the midnight hour ending.
    p['season'] = pd.to_datetime(p.operating_date).dt.month.map({12:'Winter',1:'Winter',2:'Winter',3:'Spring',4:'Spring',5:'Spring',6:'Summer',7:'Summer',8:'Summer',9:'Fall',10:'Fall',11:'Fall'})
    scores = pd.read_csv(DATA / 'model_scores.csv')
    summary = json.loads((DATA / 'summary.json').read_text())
    high = pd.read_csv(DATA / 'high_demand_scores.csv')
    audit = pd.read_csv(DATA / 'modeling_audit_scores.csv') if (DATA / 'modeling_audit_scores.csv').exists() else None
    return p, scores, summary, high, audit

missing = [f for f in REQUIRED if not (DATA/f).is_file()]
if missing:
    st.error('Required model outputs are missing: ' + ', '.join(missing))
    st.markdown('Use the repository with its committed `data/results/modeling` files. See the deployment guide.')
    st.stop()
try:
    p, scores, summary, high, audit = load_results()
    selected = summary['selected_model']
    if selected not in MODELS or not {'target','operating_date',*MODELS}.issubset(p.columns):
        raise ValueError('Unexpected model output schema.')
    annual = scores[scores.partition.eq('Test 2025')].set_index('model').loc[MODELS]
    threshold = float(summary['high_demand_threshold'])
except (ValueError, KeyError, OSError, TypeError) as exc:
    st.error(f'Unable to load project outputs: {exc}')
    st.stop()

# Check complete days against the actual duration between local midnights.
def expected_hours(date):
    start = pd.Timestamp(date)
    end = start + pd.Timedelta(days=1)
    return int((end.tz_localize('America/Los_Angeles') - start.tz_localize('America/Los_Angeles')).total_seconds()/3600)

def peak_record(day, model):
    if len(day) != expected_hours(day.operating_date.iloc[0]) or day[['target', model]].isna().any().any():
        return None
    a = day.loc[day.target.idxmax()]
    f = day.loc[day[model].idxmax()]
    return {'date':day.operating_date.iloc[0], 'observed_peak':float(a.target), 'predicted_peak':float(f[model]), 'bias':float(f[model]-a.target), 'absolute_error':abs(float(f[model]-a.target)), 'timing_error':abs((f.utc_time-a.utc_time).total_seconds()/3600), 'observed_time':a['Pacific hour ending'], 'predicted_time':f['Pacific hour ending']}

@st.cache_data
def daily_results(predictions, model):
    records = [peak_record(d, model) for _,d in predictions.groupby('operating_date', sort=True)]
    return pd.DataFrame([r for r in records if r is not None])

st.sidebar.header('Explorer settings')
focus = st.sidebar.selectbox('Model for peak diagnostics', MODELS, index=MODELS.index(selected))
comparison = st.sidebar.multiselect('Models to display in hourly chart', MODELS, default=['Weekly naive', selected])
daily = daily_results(p, focus)
if daily.empty:
    st.error('No complete eligible operating days found.'); st.stop()
mode = st.sidebar.radio('Operating dates', ['All dates', 'High-demand days', 'Largest peak errors'])
if mode == 'High-demand days':
    dates = daily.loc[daily.observed_peak.gt(threshold),'date'].tolist()
elif mode == 'Largest peak errors':
    dates = daily.nlargest(20,'absolute_error').date.tolist()
else:
    dates = sorted(p.operating_date.unique())
if not dates:
    st.warning('No operating dates match this filter.'); st.stop()
default = summary.get('local_example',{}).get('operating_date')
date = st.sidebar.selectbox('Pacific operating date', dates, index=dates.index(default) if default in dates else 0)
st.sidebar.caption(f'High-demand threshold: observed daily peak > {threshold:,.0f} MWh. This is a research threshold, not an operational alert.')
st.sidebar.caption('Forecast issue design: noon Pacific on the previous day.')

a,b,c,d = st.columns(4)
a.metric('Validation-selected model',selected)
b.metric('Selected model hourly MAE',f'{annual.loc[selected,"mae"]:,.1f} MWh')
c.metric('Reduction vs weekly naive',f'{100*(1-annual.loc[selected,"mae"]/annual.loc["Weekly naive","mae"]):.1f}%')
d.metric('Complete evaluation days',f'{int(summary["test_days"]):,}')

explore, performance, peaks, explain, methods = st.tabs([
    'Daily explorer',
    'Model performance',
    'Peak-risk diagnostics',
    'Explainability & uncertainty',
    'Methods & limitations'])
with explore:
    day = p[p.operating_date.eq(date)].copy()
    st.subheader(f'Hourly demand | {date}')
    st.caption(f'{len(day)} recorded hours; {day.target.notna().sum()} eligible observations. Pacific time labels distinguish daylight-saving hours.')
    view = day.set_index('utc_time')[['target'] + comparison].rename(columns={'target':'Observed demand'})
    st.line_chart(view, x_label='UTC hour ending', y_label='Demand (MWh)')
    st.caption('Chart uses UTC for unambiguous chronological ordering. Local Pacific hour-ending labels appear below.')
    r = peak_record(day, focus)
    st.markdown(f'**Peak diagnostics: {focus}**')
    if r is None:
        st.warning('Peak metrics are unavailable for this incomplete day or missing forecast; the true peak may be unobserved.')
    else:
        x,y,z,w=st.columns(4)
        x.metric('Observed peak',f'{r["observed_peak"]:,.0f} MWh')
        y.metric('Predicted peak',f'{r["predicted_peak"]:,.0f} MWh')
        z.metric('Peak error (predicted − observed)',f'{r["bias"]:+,.0f} MWh')
        w.metric('Peak timing error',f'{r["timing_error"]:.0f} h')
        st.write(f'Observed peak: {r["observed_time"]} | Predicted peak: {r["predicted_time"]}')
        if r['observed_peak'] > threshold:
            st.warning('This historical day exceeds the study high-demand threshold.')
    for m in MODELS:
        day[f'{m} error (MWh)'] = day[m]-day.target
    with st.expander('Inspect hourly observations and predictions', expanded=True):
        st.dataframe(day[['Pacific hour ending','target']+MODELS+[f'{focus} error (MWh)']], hide_index=True, width='stretch')
    st.download_button('Download selected day CSV', day.to_csv(index=False), f'ciso_{date}.csv','text/csv')
with performance:
    st.subheader('2025 model comparison')
    metric = st.selectbox('Comparison metric',['mae','rmse','mape','peak_mae','timing_mae'],format_func=lambda k:{'mae':'Hourly MAE (MWh)','rmse':'Hourly RMSE (MWh)','mape':'MAPE (%)','peak_mae':'Daily peak MAE (MWh)','timing_mae':'Peak timing MAE (hours)'}[k])
    st.bar_chart(annual[[metric]], y_label=metric)
    st.dataframe(annual[['n','mae','rmse','mape','peak_mae','timing_mae','complete_days']].round(2),width='stretch')
    st.caption('Lower error is better. Random forest was selected using 2022–2024 validation, not the 2025 assessment ranking.')
    st.subheader('Seasonal hourly MAE')
    errors=p[MODELS].sub(p.target,axis=0).abs().assign(season=p.season)
    seasonal=errors.groupby('season').mean().reindex(['Winter','Spring','Summer','Fall'])
    st.bar_chart(seasonal, y_label='MAE (MWh)')
    st.dataframe(seasonal.round(1),width='stretch')
    if audit is not None:
        with st.expander('Supplemental 2025 audit comparisons'):
            st.dataframe(audit[audit.year.eq(2025)].round(2),hide_index=True)
            st.caption('Post hoc candidates and differently timed EIA forecasts are context, not replacements for the original validation-selected model.')
with peaks:
    st.subheader('Peak-demand errors on complete days')
    st.caption(f'Diagnostic model: {focus}. Negative bias means underprediction.')
    st.line_chart(daily.set_index('date')[['bias']], y_label='Peak error (MWh)')
    st.subheader('High-demand subset (recorded study results)')
    st.dataframe(high.round(2),hide_index=True,width='stretch')
    st.caption('Peak MAE and peak bias are MWh; timing MAE is hours.')
    st.subheader('Largest absolute peak misses')
    st.dataframe(daily.nlargest(20,'absolute_error').round(2),hide_index=True,width='stretch')
    st.download_button('Download complete-day peak diagnostics',daily.to_csv(index=False),f'{focus.lower().replace(" ","_")}_daily_peaks.csv','text/csv')

with explain:
    st.subheader("Random Forest Model Explainability")

    st.caption(
        "Recorded explanations for the validation-selected "
        "Random Forest model. These results do not change "
        "with the sidebar model or date."
    )

    # 1. Global Feature Importance
    st.markdown("### Global Feature Importance")

    st.write(
        "Grouped permutation importance measures how much "
        "model error increases when related features are "
        "shuffled. Larger values indicate greater model "
        "reliance on that feature group."
    )

    try:
        importance = pd.read_csv(
            DATA / "grouped_permutation.csv"
        ).sort_values("mae_increase", ascending=False)

        top_feature = importance.iloc[0]

        col1, col2 = st.columns(2)

        col1.metric(
            "Most influential feature group",
            top_feature["group"]
        )

        col2.metric(
            "Increase in MAE when shuffled",
            f"{top_feature['mae_increase']:,.0f} MWh"
        )

        st.bar_chart(
            importance.set_index("group")[["mae_increase"]],
            x_label="Feature group",
            y_label="Increase in hourly MAE (MWh)"
        )

        st.dataframe(
            importance.rename(columns={
                "group": "Feature Group",
                "mae_increase": "MAE Increase (MWh)",
                "repeat_sd": "Repeat SD (MWh)"
            }).round(1),
            hide_index=True,
            width="stretch"
        )

        st.info(
            "Historical demand lags are the most influential "
            "feature group in the recorded analysis. "
            "Permutation importance measures model reliance, "
            "not causality."
        )

        # 2. Local Sensitivity Analysis
        st.divider()
        st.markdown("### Historical Case Study")

        sensitivity = pd.read_csv(
            DATA / "local_sensitivity.csv"
        )

        example = summary["local_example"]

        actual = float(example["actual"])
        predicted = float(example["predicted"])

        timestamp = pd.Timestamp(
            example["utc_time"]
        ).tz_convert("America/Los_Angeles")

        st.caption(
            f"Recorded example: "
            f"{timestamp.strftime('%Y-%m-%d %H:%M %Z')} "
            f"(hour ending). This example is independent "
            f"of the sidebar date selection."
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Observed Demand",
            f"{actual:,.0f} MWh"
        )

        col2.metric(
            "Predicted Demand",
            f"{predicted:,.0f} MWh"
        )

        col3.metric(
            "Prediction Error",
            f"{predicted - actual:+,.0f} MWh"
        )

        st.write(
            "Select a feature group to examine how the "
            "recorded prediction changes when that group "
            "is replaced with reference median values."
        )

        feature_group = st.selectbox(
            "Select feature group",
            sensitivity["group"].tolist(),
            key="explain_feature_group"
        )

        scenario = sensitivity.loc[
            sensitivity["group"] == feature_group
        ].iloc[0]

        col1, col2 = st.columns(2)

        col1.metric(
            "Median Replacement Prediction",
            f"{scenario['median_replacement_prediction']:,.0f} MWh"
        )

        col2.metric(
            "Change in Prediction",
            f"{scenario['prediction_change']:+,.0f} MWh"
        )

        st.bar_chart(
            sensitivity.set_index("group")[
                ["prediction_change"]
            ],
            x_label="Feature group",
            y_label="Change in predicted demand (MWh)"
        )

        st.dataframe(
            sensitivity.rename(columns={
                "group": "Feature Group",
                "original_prediction": "Original Prediction",
                "median_replacement_prediction":
                    "Replacement Prediction",
                "prediction_change": "Prediction Change"
            }).round(1),
            hide_index=True,
            width="stretch"
        )

        st.warning(
            "This is a recorded sensitivity analysis, not "
            "a causal estimate or an additive feature "
            "attribution. Replacement values may not "
            "represent realistic operating conditions."
        )

    except (OSError, ValueError, KeyError, TypeError,
            IndexError) as exc:
        st.warning(
            f"Recorded explanation data are unavailable: {exc}"
        )

    # 3. Model Performance Uncertainty
    st.divider()
    st.markdown("### Model Performance Uncertainty")

    st.write(
        "The recorded 95% confidence intervals describe "
        "uncertainty in historical hourly MAE estimates."
    )

    intervals = summary.get("mae_95ci", {})

    if all(model in intervals for model in MODELS):

        confidence_df = pd.DataFrame([
            {
                "Model": model,
                "Hourly MAE (MWh)":
                    float(annual.loc[model, "mae"]),
                "95% CI Lower (MWh)":
                    float(intervals[model][0]),
                "95% CI Upper (MWh)":
                    float(intervals[model][1])
            }
            for model in MODELS
        ])

        st.dataframe(
            confidence_df.round(1),
            hide_index=True,
            width="stretch"
        )

        improvement_ci = summary.get(
            "paired_mae_improvement_95ci"
        )

        if improvement_ci:
            st.success(
                "Recorded 95% confidence interval for "
                "Random Forest hourly MAE improvement "
                "over the weekly naive baseline: "
                f"{improvement_ci[0]:,.1f} to "
                f"{improvement_ci[1]:,.1f} MWh."
            )

        st.warning(
            "These are confidence intervals for aggregate "
            "historical model performance, not prediction "
            "intervals for individual hours or future peak "
            "demand. The 2025 dataset was previously explored."
        )

    else:
        st.warning(
            "Recorded confidence intervals are unavailable."
        )

    st.caption(
        "Sources: grouped_permutation.csv, "
        "local_sensitivity.csv, summary.json, "
        "and model_scores.csv."
    )

with methods:
    st.subheader('How to interpret the results')
    st.markdown('''- **Data:** EIA Form EIA-930, CISO balancing-authority footprint, 2019–2025. This is not all California electricity demand.
- **Validation:** Expanding annual windows in 2022–2024; 2025 is a previously explored retrospective assessment, not a prospective holdout.
- **Metrics:** MAE is average absolute error; RMSE gives more weight to large misses; MAPE is percentage error. Peak magnitude and peak timing are evaluated separately on complete eligible days.
- **Limitations:** Revised records, unverified reporting latency, absent weather forecasts, and systematic underprediction on high-demand days. No calibrated prediction intervals, live ingestion, dispatch advice, or demonstrated operational savings.
- **Workflow:** Select a date and model, compare the hourly forecasts, inspect magnitude and timing errors, then export difficult days for further analysis.''')
    st.write('Source: [EIA-930 data documentation](https://www.eia.gov/electricity/930-content/about.html) | [Project repository](https://github.com/darth-franky/USD-ADS-Capstone)')
