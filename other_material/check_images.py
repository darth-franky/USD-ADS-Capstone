"""Check that the five canonical research figures exist."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIGURES = (
    "figure_1_daily_demand.png",
    "figure_2_seasonal_hourly_profiles.png",
    "figure_3_month_hour_heatmap.png",
    "peak_forecast_comparison.png",
    "grouped_permutation_importance.png",
)

if __name__ == "__main__":
    missing = [name for name in FIGURES if not (ROOT / "images" / name).is_file()]
    if missing:
        raise FileNotFoundError(", ".join(missing))
    print("All five research figures are present.")
