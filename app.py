"""ADS-599 historical CISO forecast evaluation explorer."""
from pathlib import Path
import json
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'outputs' / 'week5'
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
    st.markdown('Use the repository with its committed `outputs/week5` files. See the deployment guide.')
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

explore, performance, peaks, methods = st.tabs(['Daily explorer','Model performance','Peak-risk diagnostics','Methods & limitations'])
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
        st.dataframe(day[['Pacific hour ending','target']+MODELS+[f'{focus} error (MWh)']], hide_index=True, use_container_width=True)
    st.download_button('Download selected day CSV', day.to_csv(index=False), f'ciso_{date}.csv','text/csv')
with performance:
    st.subheader('2025 model comparison')
    metric = st.selectbox('Comparison metric',['mae','rmse','mape','peak_mae','timing_mae'],format_func=lambda k:{'mae':'Hourly MAE (MWh)','rmse':'Hourly RMSE (MWh)','mape':'MAPE (%)','peak_mae':'Daily peak MAE (MWh)','timing_mae':'Peak timing MAE (hours)'}[k])
    st.bar_chart(annual[[metric]], y_label=metric)
    st.dataframe(annual[['n','mae','rmse','mape','peak_mae','timing_mae','complete_days']].round(2),use_container_width=True)
    st.caption('Lower error is better. Random forest was selected using 2022–2024 validation, not the 2025 assessment ranking.')
    st.subheader('Seasonal hourly MAE')
    errors=p[MODELS].sub(p.target,axis=0).abs().assign(season=p.season)
    seasonal=errors.groupby('season').mean().reindex(['Winter','Spring','Summer','Fall'])
    st.bar_chart(seasonal, y_label='MAE (MWh)')
    st.dataframe(seasonal.round(1),use_container_width=True)
    if audit is not None:
        with st.expander('Supplemental 2025 audit comparisons'):
            st.dataframe(audit[audit.year.eq(2025)].round(2),hide_index=True)
            st.caption('Post hoc candidates and differently timed EIA forecasts are context, not replacements for the original validation-selected model.')
with peaks:
    st.subheader('Peak-demand errors on complete days')
    st.caption(f'Diagnostic model: {focus}. Negative bias means underprediction.')
    st.line_chart(daily.set_index('date')[['bias']], y_label='Peak error (MWh)')
    st.subheader('High-demand subset (recorded study results)')
    st.dataframe(high.round(2),hide_index=True,use_container_width=True)
    st.caption('Peak MAE and peak bias are MWh; timing MAE is hours.')
    st.subheader('Largest absolute peak misses')
    st.dataframe(daily.nlargest(20,'absolute_error').round(2),hide_index=True,use_container_width=True)
    st.download_button('Download complete-day peak diagnostics',daily.to_csv(index=False),f'{focus.lower().replace(" ","_")}_daily_peaks.csv','text/csv')
with methods:
    st.subheader('How to interpret the results')
    st.markdown('''- **Data:** EIA Form EIA-930, CISO balancing-authority footprint, 2019–2025. This is not all California electricity demand.
- **Validation:** Expanding annual windows in 2022–2024; 2025 is a previously explored retrospective assessment, not a prospective holdout.
- **Metrics:** MAE is average absolute error; RMSE gives more weight to large misses; MAPE is percentage error. Peak magnitude and peak timing are evaluated separately on complete eligible days.
- **Limitations:** Revised records, unverified reporting latency, absent weather forecasts, and systematic underprediction on high-demand days. No calibrated prediction intervals, live ingestion, dispatch advice, or demonstrated operational savings.
- **Workflow:** Select a date and model, compare the hourly forecasts, inspect magnitude and timing errors, then export difficult days for further analysis.''')
    st.write('Source: [EIA-930 data documentation](https://www.eia.gov/electricity/930-content/about.html) | [Project repository](https://github.com/darth-franky/USD-ADS-Capstone)')
