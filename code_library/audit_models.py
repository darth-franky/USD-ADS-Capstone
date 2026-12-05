"""Check stronger benchmarks and a conservative historical-data scenario."""

from pathlib import Path
import json

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

from prepare_data import font


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data/results/modeling"
SOURCE = ROOT / "data/processed/ciso_day_ahead_features_2019_2025.csv"
YEARS = (2022, 2023, 2024, 2025)
WINDOWS = {
    24: ("mean", "std", "min", "max"),
    168: ("mean", "std"),
}


def load_history():
    data = pd.read_csv(SOURCE, low_memory=False)
    data["utc_time"] = pd.to_datetime(data.timestamp_utc, utc=True)
    data["cutoff"] = pd.to_datetime(data.forecast_cutoff_local, utc=True)
    data["year"] = pd.to_datetime(data.operating_date).dt.year
    data["target"] = data.raw_demand_mwh.where(data.target_observed.eq(1))
    if data.utc_time.duplicated().any() or not data.utc_time.diff().iloc[1:].eq(
        pd.Timedelta(hours=1)
    ).all():
        raise ValueError("The audit requires a continuous and unique UTC series.")
    data["lag_blend"] = pd.concat(
        [data.demand_clean_mwh.shift(lag) for lag in (48, 168, 336)], axis=1
    ).mean(axis=1)
    return data


def buffered_features(data, features):
    """Build history from raw observations with at least two hours of lead time."""
    buffered = data[features].copy()
    # Apply only contemporaneously detectable bounds. Neither EIA fills nor the
    # next-hour discontinuity rule feeds these predictors.
    raw = data.raw_demand_mwh.where(data.raw_demand_mwh.between(10000, 70877))
    history = pd.Series(raw.to_numpy(), index=data.utc_time)
    latest = pd.DatetimeIndex(data.cutoff - pd.Timedelta(hours=2))
    for lag in (48, 168, 336):
        name = f"demand_lag_{lag}h"
        available = data.utc_time - pd.Timedelta(hours=lag) <= latest
        buffered[name] = raw.shift(lag).where(available)
    for hours, operations in WINDOWS.items():
        rolling = history.rolling(hours, min_periods=1)
        for operation in operations:
            values = rolling.std(ddof=0) if operation == "std" else getattr(rolling, operation)()
            buffered[f"history_{operation}_{hours}h"] = values.reindex(latest).to_numpy()
    preceding_day = history.rolling(24, min_periods=1).mean()
    prior_mean = preceding_day.reindex(latest - pd.Timedelta(hours=24)).to_numpy()
    buffered["history_mean_change_24h"] = buffered.history_mean_24h - prior_mean
    buffered["forecast_lead_h"] = (data.utc_time - data.cutoff).dt.total_seconds() / 3600
    return buffered


def metrics(data, predictions, peak_threshold=None):
    scored = data[["operating_date", "target"]].assign(prediction=predictions)
    valid = scored.dropna()
    residual = valid.prediction - valid.target
    summary = {
        "hours": len(valid),
        "mae": residual.abs().mean(),
        "rmse": np.sqrt(residual.pow(2).mean()),
    }
    if peak_threshold is not None:
        days = scored.groupby("operating_date").agg(
            expected=("target", "size"), observed=("target", "count"),
            predicted=("prediction", "count"), actual_peak=("target", "max"),
            predicted_peak=("prediction", "max"),
        )
        days = days[
            days.expected.eq(days.observed) & days.expected.eq(days.predicted)
        ]
        peak_error = days.predicted_peak - days.actual_peak
        high_error = peak_error[days.actual_peak.ge(peak_threshold)]
        summary.update(
            peak_days=len(days), peak_mae=peak_error.abs().mean(),
            high_days=len(high_error), high_peak_mae=high_error.abs().mean(),
            high_peak_bias=high_error.mean(),
        )
    return summary


def paired_mae_interval(data, first, second):
    """Conditional paired bootstrap using the same seven-day blocks for both models."""
    delta = (first - data.target).abs() - (second - data.target).abs()
    daily = delta.groupby(data.operating_date).agg(["sum", "count"])
    rng = np.random.default_rng(599)
    days = len(daily)
    starts = rng.integers(days, size=(2000, (days + 6) // 7, 1))
    indices = ((starts + np.arange(7)) % days).reshape(2000, -1)[:, :days]
    replicates = daily["sum"].to_numpy()[indices].sum(axis=1) / daily[
        "count"
    ].to_numpy()[indices].sum(axis=1)
    return [float(x) for x in np.quantile(replicates, [0.025, 0.975])]


def plot_peak(data, path):
    day = data[data.operating_date.eq(data.loc[data.target.idxmax(), "operating_date"])]
    image = Image.new("RGB", (1050, 625), "white")
    draw = ImageDraw.Draw(image)
    top, bottom, left, right = 92, 492, 140, 1003
    series = [
        ("target", "Observed", "#172B41"),
        ("Random forest", "Random forest", "#0076AD"),
        ("lag_blend", "Three-lag baseline", "#A9541E"),
    ]
    lower = day[[column for column, _, _ in series]].min().min()
    upper = day[[column for column, _, _ in series]].max().max()
    y_min = 5000 * np.floor((lower - 500) / 5000)
    y_max = 5000 * np.ceil((upper + 500) / 5000)

    def x(index):
        return left + (right - left) * index / (len(day) - 1)

    def y(value):
        return bottom - (bottom - top) * (value - y_min) / (y_max - y_min)

    for value in range(int(y_min), int(y_max) + 1, 5000):
        draw.line((left, y(value), right, y(value)), fill="#D9E2EC", width=2)
        draw.text((left - 13, y(value)), f"{value / 1000:.0f}k",
                  font=font(32), fill="#253B50", anchor="rm")
    draw.line((left, top, left, bottom, right, bottom), fill="#253B50", width=3)
    hour_labels = day.utc_time.dt.tz_convert("America/Los_Angeles").dt.hour.to_list()
    for index in (0, 5, 11, 17, len(day) - 1):
        draw.line((x(index), bottom, x(index), bottom + 8), fill="#253B50", width=3)
        draw.text((x(index), bottom + 12), f"{hour_labels[index]:02d}:00",
                  font=font(28), fill="#253B50", anchor="mt")
    for column, label, color in series:
        points = list(zip([x(index) for index in range(len(day))], map(y, day[column])))
        draw.line(points, fill=color, width=7, joint="curve")
    for offset, (_, label, color) in zip((140, 378, 680), series):
        draw.line((offset, 48, offset + 43, 48), fill=color, width=7)
        draw.text((offset + 52, 48), label, font=font(30), fill="#253B50", anchor="lm")
    draw.text(((left + right) // 2, 587), "Pacific hour ending",
              font=font(34), fill="#253B50", anchor="mm")
    axis = Image.new("RGBA", (300, 45))
    ImageDraw.Draw(axis).text((150, 21), "Demand (MWh)", font=font(34),
                             fill="#253B50", anchor="mm")
    rotated = axis.rotate(90, expand=True)
    image.paste(rotated, (16, 138), rotated)
    image.save(path)


def plot_importance(path):
    importance = pd.read_csv(OUTPUT / "grouped_permutation.csv").sort_values(
        "mae_increase", ascending=False
    )
    image = Image.new("RGB", (1050, 470), "white")
    draw = ImageDraw.Draw(image)
    left, right, top, bottom = 360, 998, 39, 375
    maximum = 3000
    dark, accent = "#253B50", "#0076AD"

    def x(value):
        return left + (right - left) * value / maximum

    for tick in range(0, maximum + 1, 1000):
        draw.line((x(tick), top, x(tick), bottom), fill="#D9E2EC", width=2)
        draw.text((x(tick), bottom + 11), f"{tick:,}", fill=dark, font=font(31), anchor="mt")
    for position, row in enumerate(importance.itertuples()):
        center = top + 38 + position * 61
        label = "Recent demand" if row.group == "Recent demand summaries" else row.group
        draw.text((left - 16, center), label, fill=dark, font=font(31), anchor="rm")
        draw.rectangle((left, center - 16, x(row.mae_increase), center + 16), fill=accent)
        x_lo, x_hi = (x(row.mae_increase + sign * row.repeat_sd) for sign in (-1, 1))
        draw.line((x_lo, center, x_hi, center), fill=dark, width=3)
        for endpoint in (x_lo, x_hi):
            draw.line((endpoint, center - 8, endpoint, center + 8), fill=dark, width=3)

    draw.text(((left + right) // 2, 450), "Increase in hourly MAE (MWh)",
              fill=dark, font=font(32), anchor="mm")
    image.save(path)


def main():
    from sklearn.ensemble import HistGradientBoostingRegressor
    from threadpoolctl import threadpool_limits

    data = load_history()
    protocol = json.loads((OUTPUT / "protocol.json").read_text())
    original = protocol["features"]
    buffered = buffered_features(data, original)
    enhanced = original + ["demand_lag_336h", "history_mean_change_24h", "forecast_lead_h"]
    day_ends = data.groupby("operating_date").utc_time.transform("max")
    forecasts = pd.read_csv(OUTPUT / "test_predictions.csv", parse_dates=["utc_time"])
    recorded = forecasts.set_index("utc_time")
    peak_threshold = json.loads((OUTPUT / "summary.json").read_text())["high_demand_threshold"]
    rows = []
    audit_predictions = {}

    with threadpool_limits(limits=2):
        for year in YEARS:
            assess = data[data.year.eq(year)].copy()
            train = day_ends.lt(assess.cutoff.min()) & data.target.notna()
            peak = peak_threshold if year == 2025 else None
            baseline = assess.lag_blend.fillna(data.loc[train, "target"].median())
            rows.append(dict(year=year, model="Three-lag baseline", **metrics(assess, baseline, peak)))
            for name, columns in (
                ("Boosting with buffered raw history", original),
                ("Boosting with buffered raw history and added features", enhanced),
            ):
                regressor = HistGradientBoostingRegressor(
                    max_iter=200, learning_rate=0.08, l2_regularization=1,
                    max_leaf_nodes=31, early_stopping=False, random_state=599,
                )
                regressor.fit(buffered.loc[train, columns], data.loc[train, "target"])
                prediction = regressor.predict(buffered.loc[assess.index, columns])
                if year == 2025:
                    audit_predictions[name] = pd.Series(prediction, index=assess.index)
                rows.append(dict(
                    year=year, model=name,
                    **metrics(assess, pd.Series(prediction, index=assess.index), peak),
                ))
            if year == 2025:
                # The EIA forecast is a descriptive reference on matched assessment rows.
                rows.append(dict(
                    year=year, model="EIA published forecast (different timing)",
                    **metrics(assess, assess.eia_demand_forecast_mwh, peak),
                ))

    assessment = data[data.year.eq(2025)].copy()
    if not recorded.index.is_unique or not np.array_equal(
        assessment.target.to_numpy(), recorded.target.reindex(assessment.utc_time).to_numpy(),
        equal_nan=True,
    ):
        raise ValueError("Recorded 2025 targets do not align to the source UTC series.")
    for name in ("Random forest", "Gradient boosting"):
        assessment[name] = recorded[name].reindex(assessment.utc_time).to_numpy()
        if assessment[name].isna().any():
            raise ValueError("Recorded 2025 predictions do not align to the source UTC series.")
        eia_match = assessment.eia_demand_forecast_mwh.notna()
        eia_predictions = assessment[name].where(eia_match)
        rows.append(dict(
            year=2025, model=f"{name} (EIA common rows)",
            **metrics(assessment, eia_predictions, peak_threshold),
        ))
    results = pd.DataFrame(rows)
    results.to_csv(OUTPUT / "modeling_audit_scores.csv", index=False, float_format="%.8f")
    audit = {
        "forest_minus_boosting_mae_interval": paired_mae_interval(
            assessment, assessment["Random forest"], assessment["Gradient boosting"]
        ),
        "three_lag_baseline_minus_forest_mae_interval": paired_mae_interval(
            assessment, assessment.lag_blend, assessment["Random forest"]
        ),
        "forest_minus_enhanced_boosting_mae_interval": paired_mae_interval(
            assessment, assessment["Random forest"],
            audit_predictions["Boosting with buffered raw history and added features"],
        ),
        "buffer_hours": 2,
        "peak_figure_operating_date": assessment.loc[assessment.target.idxmax(), "operating_date"],
    }
    (OUTPUT / "modeling_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    (ROOT / "images").mkdir(exist_ok=True)
    plot_peak(assessment, ROOT / "images" / "peak_forecast_comparison.png")
    plot_importance(ROOT / "images" / "grouped_permutation_importance.png")
    print(results.to_string(index=False))
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
