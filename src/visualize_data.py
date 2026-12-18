from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

from sqlalchemy import create_engine
from matplotlib.ticker import PercentFormatter

BASE_DIR = Path(__file__).resolve().parent.parent

CHART_DIR = BASE_DIR / "reports" / "charts"

CHART_DIR.mkdir(
    parents=True,
    exist_ok=True
)

engine = create_engine(
    "postgresql+psycopg2:///chainintel?host=/tmp"
)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
    "axes.titlesize": 16,
    "figure.facecolor": "white",
    "axes.facecolor": "white"
})

BLUE = "#2457A7"
GREEN = "#168C65"
RED = "#D16B50"
GREY = "#667085"


def read_data(query):

    with engine.connect() as connection:
        return pd.read_sql(query, connection)


def save_chart(fig, filename):

    fig.tight_layout()

    fig.savefig(
        CHART_DIR / filename,
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )

    plt.close(fig)

    print(f"Generated: {filename}")


print("=" * 65)
print("CHAININTEL - BUSINESS VISUALISATIONS")
print("=" * 65)


# CHART 1 - Monthly merchandise sales

monthly_sales = read_data("""
    SELECT
        DATE_TRUNC('month', order_date) AS month,
        SUM(merchandise_sales) AS sales
    FROM analytics.order_summary
    WHERE order_status = 'delivered'
        AND order_date >= '2017-01-01'
        AND order_date < '2018-09-01'
    GROUP BY 1
    ORDER BY 1
""")

fig, ax = plt.subplots(figsize=(12, 6))

ax.plot(
    monthly_sales["month"],
    monthly_sales["sales"] / 1_000_000,
    color=BLUE,
    linewidth=2.5,
    marker="o"
)

ax.set_title("Monthly Delivered Merchandise Sales")
ax.set_ylabel("Merchandise sales (million BRL)")
ax.set_xlabel("Month")

ax.grid(axis="y", alpha=0.2)

fig.autofmt_xdate()

save_chart(fig, "01_monthly_sales.png")


# CHART 2 - Delivery performance

delivery = read_data("""
    SELECT
        customer_state,
        COUNT(*) AS eligible_orders,
        COUNT(*) FILTER (
            WHERE late_delivery IS TRUE
        ) AS late_orders,
        100.0 * COUNT(*) FILTER (
            WHERE late_delivery IS TRUE
        ) / COUNT(*) AS late_rate
    FROM analytics.order_summary
    WHERE delivery_eligible IS TRUE
    GROUP BY customer_state
    HAVING COUNT(*) >= 100
    ORDER BY late_rate DESC
    LIMIT 10
""")

delivery = delivery.sort_values("late_rate")

fig, ax = plt.subplots(figsize=(10, 6))

bars = ax.barh(
    delivery["customer_state"],
    delivery["late_rate"],
    color=RED
)

ax.bar_label(
    bars,
    fmt="%.1f%%",
    padding=4
)

ax.set_title("States With the Highest Late Delivery Rates")

ax.set_xlabel("Late delivery rate")

ax.xaxis.set_major_formatter(
    PercentFormatter(xmax=100)
)

ax.set_xlim(
    0,
    delivery["late_rate"].max() * 1.25
)

save_chart(fig, "02_delivery_performance.png")


# CHART 3 - Operational impact by state

impact = read_data("""
    SELECT
        customer_state,
        COUNT(*) FILTER (
            WHERE late_delivery IS TRUE
        ) AS late_orders
    FROM analytics.order_summary
    WHERE delivery_eligible IS TRUE
    GROUP BY customer_state
    ORDER BY late_orders DESC
    LIMIT 10
""")

impact = impact.sort_values("late_orders")

fig, ax = plt.subplots(figsize=(10, 6))

bars = ax.barh(
    impact["customer_state"],
    impact["late_orders"],
    color=BLUE
)

ax.bar_label(
    bars,
    padding=4,
    fmt="%.0f"
)

ax.set_title("States With the Most Delayed Orders")
ax.set_xlabel("Number of late orders")

ax.set_xlim(
    0,
    impact["late_orders"].max() * 1.2
)

save_chart(fig, "03_operational_impact.png")


# CHART 4 - Customer satisfaction

satisfaction = read_data("""
    SELECT
        CASE
            WHEN late_delivery IS TRUE
                THEN 'Late'
            ELSE 'On time'
        END AS delivery_status,
        AVG(average_review_score) AS rating
    FROM analytics.order_summary
    WHERE delivery_eligible IS TRUE
        AND average_review_score IS NOT NULL
    GROUP BY 1
    ORDER BY rating DESC
""")

fig, ax = plt.subplots(figsize=(8, 6))

colors = [
    GREEN if status == "On time" else RED
    for status in satisfaction["delivery_status"]
]

bars = ax.bar(
    satisfaction["delivery_status"],
    satisfaction["rating"],
    color=colors,
    width=0.5
)

ax.bar_label(
    bars,
    fmt="%.2f",
    padding=5
)

ax.set_title("Delivery Performance and Customer Satisfaction")
ax.set_ylabel("Average review score")
ax.set_ylim(0, 5)

save_chart(fig, "04_customer_satisfaction.png")


# CHART 5 - Top-selling product categories

categories = read_data("""
    SELECT
        p.product_category_english AS category,
        SUM(i.price) AS sales
    FROM warehouse.fact_order_items i
    JOIN warehouse.dim_product p
        ON i.product_id = p.product_id
    JOIN warehouse.fact_orders o
        ON i.order_id = o.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY 1
    ORDER BY sales DESC
    LIMIT 10
""")

categories = categories.sort_values("sales")

categories["category"] = (
    categories["category"]
    .str.replace("_", " ")
    .str.title()
)

fig, ax = plt.subplots(figsize=(12, 7))

bars = ax.barh(
    categories["category"],
    categories["sales"] / 1_000_000,
    color=BLUE
)

ax.bar_label(
    bars,
    fmt="%.2f",
    padding=4
)

ax.set_title("Top 10 Product Categories by Merchandise Sales")
ax.set_xlabel("Merchandise sales (million BRL)")

ax.set_xlim(
    0,
    categories["sales"].max() / 1_000_000 * 1.2
)

save_chart(fig, "05_product_category_sales.png")


engine.dispose()

print("\n" + "=" * 65)
print("ALL BUSINESS VISUALISATIONS COMPLETED")
print("=" * 65)

print(f"Charts saved to: {CHART_DIR}")