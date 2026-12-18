from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sqlalchemy import create_engine
from statsmodels.tsa.holtwinters import Holt


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

REPORT_DIR = BASE_DIR / "reports"
DATA_DIR = BASE_DIR / "data" / "processed"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

HORIZON = 4
MIN_TRAIN_WEEKS = 26

print("=" * 65)
print("CHAININTEL - DEMAND FORECASTING ENGINE")
print("=" * 65)


# Connect to PostgreSQL
engine = create_engine(
    "postgresql+psycopg2:///chainintel?host=/tmp"
)

query = """
SELECT
    order_week,
    COUNT(*) AS weekly_orders
FROM warehouse.fact_orders
WHERE order_date >= '2017-01-02'
    AND order_date < '2018-08-20'
GROUP BY order_week
ORDER BY order_week
"""

with engine.connect() as connection:
    data = pd.read_sql(query, connection)

engine.dispose()


# Prepare the time series
data["order_week"] = pd.to_datetime(
    data["order_week"]
)

series = (
    data.set_index("order_week")["weekly_orders"]
    .sort_index()
    .astype(float)
    .asfreq("W-MON")
)

if series.isna().any():
    raise ValueError(
        "Missing weeks detected. "
        "Investigate before forecasting."
    )

if len(series) < MIN_TRAIN_WEEKS + HORIZON * 2:
    raise ValueError(
        "Insufficient history for model validation."
    )

print(f"\nAvailable weekly observations: {len(series)}")


# Forecast models
def naive_forecast(train, horizon):

    return np.repeat(
        train.iloc[-1],
        horizon
    )


def moving_average_forecast(train, horizon):

    return np.repeat(
        train.tail(4).mean(),
        horizon
    )


def holt_forecast(train, horizon):

    model = Holt(
        train,
        damped_trend=True,
        initialization_method="estimated"
    ).fit()

    return np.maximum(
        np.asarray(model.forecast(horizon)),
        0
    )


models = {
    "Naive": naive_forecast,
    "Moving Average": moving_average_forecast,
    "Holt Damped Trend": holt_forecast
}


# Forecast evaluation metrics
def calculate_metrics(actual, predicted):

    actual = np.asarray(actual)
    predicted = np.asarray(predicted)

    errors = actual - predicted

    mae = np.mean(
        np.abs(errors)
    )

    rmse = np.sqrt(
        np.mean(errors ** 2)
    )

    wape = (
        np.sum(np.abs(errors))
        / np.sum(np.abs(actual))
        * 100
        if np.sum(np.abs(actual)) > 0
        else np.nan
    )

    bias = np.mean(
        predicted - actual
    )

    return {
        "MAE": mae,
        "RMSE": rmse,
        "WAPE": wape,
        "Forecast_Bias": bias
    }


# Reserve the final four weeks for testing
development = series.iloc[:-HORIZON]

test = series.iloc[-HORIZON:]

validation_results = []
backtest_records = []


# Rolling-origin cross-validation
print("\nRunning model cross-validation...\n")

for model_name, forecast_function in models.items():

    actual_values = []
    predicted_values = []

    for end in range(
        MIN_TRAIN_WEEKS,
        len(development) - HORIZON + 1,
        HORIZON
    ):

        fold_train = development.iloc[:end]

        fold_test = development.iloc[
            end:end + HORIZON
        ]

        predictions = forecast_function(
            fold_train,
            HORIZON
        )

        actual_values.extend(
            fold_test.values
        )

        predicted_values.extend(
            predictions
        )

        for week, actual, prediction in zip(
            fold_test.index,
            fold_test.values,
            predictions
        ):

            backtest_records.append({
                "model": model_name,
                "week": week,
                "actual_orders": actual,
                "predicted_orders": prediction
            })

    metrics = calculate_metrics(
        actual_values,
        predicted_values
    )

    validation_results.append({
        "Model": model_name,
        **metrics
    })


# Compare validation performance
validation_report = pd.DataFrame(
    validation_results
).sort_values("WAPE")

best_model_name = validation_report.iloc[0]["Model"]

print("\nMODEL VALIDATION RESULTS")

print(
    validation_report.round(2).to_string(
        index=False
    )
)

print(
    f"\nSelected model: {best_model_name}"
)


# Evaluate on untouched test observations
holdout_predictions = models[best_model_name](
    development,
    HORIZON
)

holdout_metrics = calculate_metrics(
    test.values,
    holdout_predictions
)

print("\nHOLDOUT TEST RESULTS")

for metric, value in holdout_metrics.items():
    print(f"{metric}: {value:.2f}")


# Generate the final historical forecast
forecast_values = models[best_model_name](
    series,
    HORIZON
)

future_dates = pd.date_range(
    start=series.index[-1] + pd.Timedelta(weeks=1),
    periods=HORIZON,
    freq="W-MON"
)

forecast_df = pd.DataFrame({
    "week": future_dates,
    "forecast_orders": np.rint(
        forecast_values
    ).astype(int),
    "model": best_model_name
})

print("\nFOUR-WEEK DEMAND FORECAST")

print(
    forecast_df.to_string(index=False)
)


# Export evaluation reports
validation_report.to_csv(
    REPORT_DIR / "forecast_model_comparison.csv",
    index=False
)

pd.DataFrame(backtest_records).to_csv(
    REPORT_DIR / "forecast_backtest.csv",
    index=False
)

pd.DataFrame([{
    "Model": best_model_name,
    **holdout_metrics
}]).to_csv(
    REPORT_DIR / "forecast_holdout_metrics.csv",
    index=False
)

pd.DataFrame({
    "week": test.index,
    "actual_orders": test.values,
    "predicted_orders": holdout_predictions
}).to_csv(
    REPORT_DIR / "forecast_holdout_predictions.csv",
    index=False
)

forecast_df.to_csv(
    DATA_DIR / "weekly_forecast.csv",
    index=False
)


# Create the forecast visualisation
plt.style.use("ggplot")

fig, ax = plt.subplots(
    figsize=(14, 7)
)

ax.plot(
    series.index,
    series.values,
    label="Historical orders",
    color="#2457A7",
    linewidth=2
)

ax.plot(
    test.index,
    holdout_predictions,
    label="Holdout predictions",
    color="#E6A23C",
    linewidth=2,
    linestyle="--",
    marker="o"
)

ax.plot(
    future_dates,
    forecast_values,
    label="Four-week forecast",
    color="#168C65",
    linewidth=2.5,
    linestyle="--",
    marker="o"
)

ax.axvline(
    x=test.index[0],
    color="#777777",
    linestyle=":",
    label="Holdout period begins"
)

ax.set_title(
    "ChainIntel | Weekly Order Demand Forecast",
    fontsize=18,
    fontweight="bold"
)

ax.set_xlabel("Week")
ax.set_ylabel("Number of orders")

ax.legend()

fig.autofmt_xdate()

plt.tight_layout()

plt.savefig(
    REPORT_DIR / "demand_forecast.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\n" + "=" * 65)
print("FORECASTING COMPLETED")
print("=" * 65)

print(
    "Forecast chart: reports/demand_forecast.png"
)

print(
    "Forecast data: data/processed/weekly_forecast.csv"
)