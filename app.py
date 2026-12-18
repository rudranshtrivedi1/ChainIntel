from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

import streamlit as st
from sqlalchemy import create_engine


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

REPORT_DIR = BASE_DIR / "reports"
DATA_DIR = BASE_DIR / "data" / "processed"

BLUE = "#2457A7"
GREEN = "#168C65"
RED = "#D16B50"

st.set_page_config(
    page_title="ChainIntel",
    page_icon="📊",
    layout="wide"
)


# ==================================================
# DATABASE CONNECTION
# ==================================================

def cloud_database_url():
    import os

    if os.getenv("CHAININTEL_LOCAL") == "1":
        return None

    url = os.getenv("CHAININTEL_DATABASE_URL")

    if not url:
        try:
            url = st.secrets.get("CHAININTEL_DATABASE_URL")
        except FileNotFoundError:
            return None

    return url


@st.cache_resource
def connect_database(url):
    from sqlalchemy.engine import make_url

    if url:
        db_url = make_url(url)

        if db_url.username != "chainintel_reader":
            raise ValueError("A read-only database user is required.")

        return create_engine(
            db_url.set(drivername="postgresql+psycopg2"),
            pool_pre_ping=True
        )

    return create_engine(
        "postgresql+psycopg2:///chainintel?host=/tmp"
    )


@st.cache_data(ttl=300)
def load_orders(url):

    engine = connect_database(url)

    query = """
        SELECT *
        FROM analytics.order_summary
    """

    with engine.connect() as connection:
        df = pd.read_sql(query, connection)

    df["order_date"] = pd.to_datetime(
        df["order_date"]
    )

    return df


@st.cache_data(ttl=300)
def load_items(url):

    engine = connect_database(url)

    if url:
        query = """
            SELECT order_id, seller_id, price,
                   freight_value, category
            FROM analytics.item_summary
        """
        with engine.connect() as connection:
            return pd.read_sql(query, connection)

    query = """
        SELECT
            i.order_id,
            i.seller_id,
            i.price,
            i.freight_value,
            p.product_category_english AS category
        FROM warehouse.fact_order_items i
        JOIN warehouse.dim_product p
            ON i.product_id = p.product_id
    """

    with engine.connect() as connection:
        return pd.read_sql(query, connection)


try:

    db_url = cloud_database_url()
    orders = load_orders(db_url)
    items = load_items(db_url)

except Exception as error:
    import traceback

    original = getattr(error, "orig", error)
    details = str(original).lower()

    checks = {
        "password authentication": "Authentication failed",
        "permission denied": "Permission denied",
        "could not translate host": "DNS failure",
        "timeout": "Connection timeout",
        "connection refused": "Connection refused",
        "no such file or directory": "Local database fallback",
        "channel binding": "Channel binding error",
        "ssl": "SSL connection error",
        "does not exist": "Database or relation missing",
        "no module named": "Missing Python dependency",
        "read-only database user": "Incorrect database role"
    }

    diagnosis = next(
        (value for key, value in checks.items() if key in details),
        "Unclassified database error"
    )

    try:
        configured = bool(cloud_database_url())
    except Exception:
        configured = False

    print("CHAININTEL DIAGNOSTICS", flush=True)
    print("Cloud URL configured:", configured, flush=True)
    print("Error type:", type(original).__name__, flush=True)
    print("Diagnosis:", diagnosis, flush=True)
    print("SQLSTATE:", getattr(original, "pgcode", None), flush=True)


    st.error(
        "Database connection failed. Check connection settings."
    )

    st.stop()


# ==================================================
# SIDEBAR NAVIGATION AND FILTERS
# ==================================================

st.sidebar.title("ChainIntel")

st.sidebar.caption(
    "Supply Chain & Operations Intelligence"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Logistics Intelligence",
        "Seller Intelligence",
        "Customer Intelligence",
        "Demand Forecasting"
    ]
)

st.sidebar.divider()

min_date = orders["order_date"].min().date()
max_date = orders["order_date"].max().date()

date_range = st.sidebar.date_input(
    "Order date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

states = sorted(
    orders["customer_state"].dropna().unique()
)

selected_states = st.sidebar.multiselect(
    "Customer state",
    options=states,
    placeholder="All states"
)

st.sidebar.caption(
    "Source: Olist Brazilian E-Commerce Dataset"
)

st.sidebar.caption(
    "Historical data • 2016–2018 • Currency: BRL"
)


# ==================================================
# FILTER DATA
# ==================================================

if len(date_range) != 2:

    st.info("Select both a start and end date.")

    st.stop()

start_date, end_date = date_range

filtered = orders[
    (
        orders["order_date"]
        >= pd.Timestamp(start_date)
    )
    &
    (
        orders["order_date"]
        <= pd.Timestamp(end_date)
    )
].copy()

if selected_states:

    filtered = filtered[
        filtered["customer_state"].isin(
            selected_states
        )
    ]

if filtered.empty and page != "Demand Forecasting":

    st.warning("No records match these filters.")

    st.stop()

delivered = filtered[
    filtered["order_status"] == "delivered"
].copy()

eligible = filtered[
    filtered["delivery_eligible"] == True
].copy()

delivered_items = items[
    items["order_id"].isin(
        delivered["order_id"]
    )
].copy()


def percentage(numerator, denominator):

    if denominator == 0:
        return 0

    return 100 * numerator / denominator


def money(value):

    if abs(value) >= 1_000_000:
        return f"R$ {value / 1_000_000:,.2f}M"

    elif abs(value) >= 1_000:
        return f"R$ {value / 1_000:,.2f}K"

    return f"R$ {value:,.2f}"


# ==================================================
# PAGE 1 - EXECUTIVE OVERVIEW
# ==================================================

if page == "Executive Overview":

    st.title("Executive Overview")

    st.caption(
        "Marketplace sales and operational performance"
    )

    sales = delivered[
        "merchandise_sales"
    ].sum()

    on_time = percentage(
        eligible["late_delivery"].eq(False).sum(),
        len(eligible)
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Merchandise Sales",
        money(sales), border=True
    )

    c2.metric(
        "Total Orders",
        f"{len(filtered):,}", border=True
    )

    c3.metric(
        "On-Time Delivery",
        f"{on_time:.2f}%" if len(eligible) else "N/A", border=True
    )

    c4.metric(
        "Average Delivery",
        f"{delivered['delivery_days'].mean():.2f} days"
        if delivered["delivery_days"].notna().any()
        else "N/A", border=True
    )

    monthly = (
        delivered.groupby(
            pd.Grouper(
                key="order_date",
                freq="MS"
            )
        )["merchandise_sales"]
        .sum()
        .reset_index()
    )

    fig = px.line(
        monthly,
        x="order_date",
        y="merchandise_sales",
        markers=True,
        title="Monthly Merchandise Sales",
        labels={
            "order_date": "Month",
            "merchandise_sales": "Sales (BRL)"
        }
    )

    fig.update_traces(
        line_color=BLUE
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    c1, c2 = st.columns(2)

    status = (
        filtered["order_status"]
        .value_counts()
        .rename_axis("status")
        .reset_index(name="orders")
    )

    c1.plotly_chart(
        px.pie(
            status,
            names="status",
            values="orders",
            hole=0.55,
            title="Order Status"
        ),
        width="stretch"
    )

    categories = (
        delivered_items.groupby("category")["price"]
        .sum()
        .nlargest(10)
        .sort_values()
        .reset_index()
    )

    c2.plotly_chart(
        px.bar(
            categories,
            x="price",
            y="category",
            orientation="h",
            title="Top Product Categories",
            color_discrete_sequence=[BLUE],
            labels={
                "price": "Sales (BRL)",
                "category": "Category"
            }
        ),
        width="stretch"
    )

    st.caption(
        "Boundary months may contain incomplete observations. "
        "Merchandise sales are not the marketplace's "
        "recognised accounting revenue."
    )


# ==================================================
# PAGE 2 - LOGISTICS INTELLIGENCE
# ==================================================

elif page == "Logistics Intelligence":

    st.title("Logistics Intelligence")

    late_orders = eligible[
        eligible["late_delivery"] == True
    ]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Late Deliveries",
        f"{len(late_orders):,}", border=True
    )

    c2.metric(
        "Late Delivery Rate",
        f"{percentage(len(late_orders), len(eligible)):.2f}%"
        if len(eligible) else "N/A", border=True
    )

    c3.metric(
        "Freight Charges",
        money(delivered["freight_charges"].sum()), border=True
    )

    region = (
        eligible.groupby("customer_state")
        .agg(
            eligible_orders=("order_id", "count"),
            late_orders=("late_delivery", "sum")
        )
        .reset_index()
    )

    region["late_rate"] = (
        region["late_orders"]
        / region["eligible_orders"] * 100
    )

    region = region[
        region["eligible_orders"] >= 100
    ]

    st.caption(
        "Regional comparisons require at least "
        "100 eligible deliveries."
    )

    c1, c2 = st.columns(2)

    c1.plotly_chart(
        px.bar(
            region.sort_values(
                "late_rate",
                ascending=True
            ),
            x="late_rate",
            y="customer_state",
            orientation="h",
            title="Late Delivery Rate by State",
            color_discrete_sequence=[RED],
            labels={"late_rate": "Late deliveries (%)"}
        ),
        width="stretch"
    )

    c2.plotly_chart(
        px.bar(
            region.sort_values(
                "late_orders",
                ascending=True
            ),
            x="late_orders",
            y="customer_state",
            orientation="h",
            title="Delayed Orders by State",
            color_discrete_sequence=[BLUE]
        ),
        width="stretch"
    )

    st.plotly_chart(
        px.histogram(
            delivered.dropna(
                subset=["delivery_days"]
            ),
            x="delivery_days",
            nbins=50,
            title="Delivery Time Distribution",
            color_discrete_sequence=[BLUE]
        ),
        width="stretch"
    )

    st.dataframe(
        region.sort_values(
            "late_orders",
            ascending=False
        ),
        width="stretch",
        hide_index=True
    )


# ==================================================
# PAGE 3 - SELLER INTELLIGENCE
# ==================================================

elif page == "Seller Intelligence":

    st.title("Seller Intelligence")

    seller_orders = (
        items[["seller_id", "order_id"]]
        .drop_duplicates()
        .merge(
            eligible[
                ["order_id", "late_delivery"]
            ],
            on="order_id",
            how="inner"
        )
    )

    performance = (
        seller_orders.groupby("seller_id")
        .agg(
            orders=("order_id", "count"),
            late_orders=("late_delivery", "sum")
        )
        .reset_index()
    )

    performance["late_rate"] = (
        performance["late_orders"]
        / performance["orders"] * 100
    )

    minimum_orders = st.slider(
        "Minimum eligible orders per seller",
        min_value=10,
        max_value=100,
        value=30
    )

    performance = performance[
        performance["orders"] >= minimum_orders
    ].copy()

    performance["risk"] = pd.cut(
        performance["late_rate"],
        bins=[-1, 8, 15, float("inf")],
        labels=[
            "Low observed risk",
            "Needs improvement",
            "High risk"
        ],
        right=False
    )

    c1, c2 = st.columns(2)

    c1.metric(
        "Evaluated Sellers",
        f"{len(performance):,}", border=True
    )

    c2.metric(
        "High-Risk Sellers",
        f"{(performance['risk'] == 'High risk').sum():,}", border=True
    )

    st.plotly_chart(
        px.scatter(
            performance,
            x="orders",
            y="late_rate",
            size="orders",
            color="risk",
            hover_data=["seller_id", "late_orders"],
            title="Seller Volume vs Delivery Risk",
            labels={
                "orders": "Eligible orders",
                "late_rate": "Late delivery rate (%)"
            }
        ),
        width="stretch"
    )

    st.dataframe(
        performance.sort_values(
            "late_orders",
            ascending=False
        ),
        width="stretch",
        hide_index=True
    )

    st.caption(
        "Risk thresholds are analytical assumptions. "
        "Seller-associated delivery delays do not "
        "establish seller responsibility."
    )


# ==================================================
# PAGE 4 - CUSTOMER INTELLIGENCE
# ==================================================

elif page == "Customer Intelligence":

    st.title("Customer Intelligence")

    customer_counts = (
        filtered.groupby(
            "customer_unique_id"
        )["order_id"]
        .nunique()
    )

    repeat_rate = percentage(
        (customer_counts > 1).sum(),
        len(customer_counts)
    )

    reviewed = eligible.dropna(
        subset=["average_review_score"]
    ).copy()

    reviewed["delivery_status"] = (
        reviewed["late_delivery"].map({
            True: "Late",
            False: "On time"
        })
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Unique Customers",
        f"{len(customer_counts):,}", border=True
    )

    c2.metric(
        "Repeat Customer Rate",
        f"{repeat_rate:.2f}%", border=True
    )

    rating = filtered[
        "average_review_score"
    ].mean()

    c3.metric(
        "Average Reviewed-Order Rating",
        f"{rating:.2f}/5"
        if pd.notna(rating) else "N/A", border=True
    )

    ratings = (
        reviewed.groupby("delivery_status")[
            "average_review_score"
        ]
        .mean()
        .reset_index()
    )

    fig = px.bar(
        ratings,
        x="delivery_status",
        y="average_review_score",
        color="delivery_status",
        title="Customer Rating by Delivery Performance",
        color_discrete_map={
            "On time": GREEN,
            "Late": RED
        },
        text_auto=".2f"
    )

    fig.update_yaxes(
        range=[0, 5]
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.caption(
        "Repeat purchasing is measured within the "
        "selected date and geographic filters. "
        "Review comparisons indicate association, "
        "not causation."
    )


# ==================================================
# PAGE 5 - DEMAND FORECASTING
# ==================================================

elif page == "Demand Forecasting":

    st.title("Demand Forecasting")

    st.info(
        "This page shows the fixed historical forecasting "
        "experiment. Sidebar date and state filters "
        "do not apply here."
    )

    comparison = pd.read_csv(
        REPORT_DIR / "forecast_model_comparison.csv"
    )

    holdout = pd.read_csv(
        REPORT_DIR / "forecast_holdout_metrics.csv"
    )

    predictions = pd.read_csv(
        REPORT_DIR / "forecast_holdout_predictions.csv"
    )

    forecast = pd.read_csv(
        DATA_DIR / "weekly_forecast.csv"
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Selected Model",
        holdout.iloc[0]["Model"], border=True
    )

    c2.metric(
        "Holdout WAPE",
        f"{holdout.iloc[0]['WAPE']:.2f}%", border=True
    )

    c3.metric(
        "Forecast Orders",
        f"{forecast['forecast_orders'].sum():,}", border=True
    )

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=predictions["week"],
            y=predictions["actual_orders"],
            mode="lines+markers",
            name="Actual test orders",
            line=dict(color=BLUE)
        )
    )

    fig.add_trace(
        go.Scatter(
            x=predictions["week"],
            y=predictions["predicted_orders"],
            mode="lines+markers",
            name="Test predictions",
            line=dict(color=RED, dash="dash")
        )
    )

    fig.add_trace(
        go.Scatter(
            x=forecast["week"],
            y=forecast["forecast_orders"],
            mode="lines+markers",
            name="Four-week forecast",
            line=dict(color=GREEN, dash="dash")
        )
    )

    fig.update_layout(
        title="Historical Demand Forecast",
        xaxis_title="Week",
        yaxis_title="Orders"
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.subheader("Model Comparison")

    st.dataframe(
        comparison.round(2),
        width="stretch",
        hide_index=True
    )

    st.subheader("Forecast Values")

    st.dataframe(
        forecast,
        width="stretch",
        hide_index=True
    )

    st.caption(
        "Historical forecast based on data through "
        "19 August 2018. Point predictions only."
    )


st.divider()

st.caption(
    "ChainIntel | Supply Chain & Operations Intelligence "
    "| Portfolio Project by Rudransh Trivedi"
)