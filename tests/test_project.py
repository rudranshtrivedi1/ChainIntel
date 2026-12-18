from pathlib import Path

import pandas as pd
import pytest

from sqlalchemy import create_engine, text
from streamlit.testing.v1 import AppTest


BASE_DIR = Path(__file__).resolve().parent.parent

REPORT_DIR = BASE_DIR / "reports"
DATA_DIR = BASE_DIR / "data" / "processed"


@pytest.fixture(scope="module")
def engine():

    connection = create_engine(
        "postgresql+psycopg2:///chainintel?host=/tmp"
    )

    yield connection

    connection.dispose()


# TEST 1 - Database record counts

def test_database_record_counts(engine):

    expected = {
        "dim_customer": 99441,
        "dim_seller": 3095,
        "dim_product": 32951,
        "fact_orders": 99441,
        "fact_order_items": 112650,
        "fact_payments": 103886,
        "fact_reviews": 99224,
        "dim_geolocation": 738332,
        "category_translation": 71
    }

    with engine.connect() as connection:

        for table, expected_count in expected.items():

            actual = connection.execute(
                text(
                    f"SELECT COUNT(*) "
                    f"FROM warehouse.{table}"
                )
            ).scalar_one()

            assert actual == expected_count, (
                f"Row count mismatch in {table}"
            )


# TEST 2 - Prevent duplicate order records

def test_order_view_grain(engine):

    with engine.connect() as connection:

        result = connection.execute(
            text("""
                SELECT
                    COUNT(*) AS total_records,
                    COUNT(DISTINCT order_id)
                        AS unique_orders
                FROM analytics.order_summary
            """)
        ).one()

        assert result.total_records == 99441

        assert (
            result.total_records
            == result.unique_orders
        )


# TEST 3 - Verify merchandise sales

def test_merchandise_sales(engine):

    with engine.connect() as connection:

        sales = connection.execute(
            text("""
                SELECT SUM(merchandise_sales)
                FROM analytics.order_summary
                WHERE order_status = 'delivered'
            """)
        ).scalar_one()

    assert float(sales) == pytest.approx(
        13221498.11,
        abs=0.01
    )


# TEST 4 - Verify delivery rate

def test_delivery_rate(engine):

    with engine.connect() as connection:

        result = connection.execute(
            text("""
                SELECT
                    COUNT(*) AS eligible_orders,

                    COUNT(*) FILTER (
                        WHERE late_delivery IS FALSE
                    ) AS on_time_orders

                FROM analytics.order_summary

                WHERE delivery_eligible IS TRUE
            """)
        ).one()

    assert result.eligible_orders == 96470

    assert result.on_time_orders == 89936

    rate = (
        result.on_time_orders
        / result.eligible_orders * 100
    )

    assert rate == pytest.approx(
        93.23,
        abs=0.01
    )


# TEST 5 - Verify forecasting output

def test_forecast_output():

    forecast = pd.read_csv(
        DATA_DIR / "weekly_forecast.csv"
    )

    comparison = pd.read_csv(
        REPORT_DIR / "forecast_model_comparison.csv"
    )

    assert len(forecast) == 4

    assert (
        forecast["forecast_orders"] >= 0
    ).all()

    assert forecast["week"].is_unique

    best_model = comparison.loc[
        comparison["WAPE"].idxmin(),
        "Model"
    ]

    assert (
        forecast["model"] == best_model
    ).all()


# TEST 6 - Test all dashboard pages

@pytest.mark.parametrize(
    "page",
    [
        "Executive Overview",
        "Logistics Intelligence",
        "Seller Intelligence",
        "Customer Intelligence",
        "Demand Forecasting"
    ]
)
def test_dashboard_pages(page):

    app = AppTest.from_file(
        str(BASE_DIR / "app.py"),
        default_timeout=60
    )

    app.run()

    assert not app.exception

    app.sidebar.radio[0].set_value(
        page
    ).run()

    assert not app.exception

    assert not app.error

    assert any(
        title.value == page
        for title in app.title
    )


# TEST 7 - Verify geographic filtering

def test_state_filter(engine):

    with engine.connect() as connection:

        expected = connection.execute(
            text("""
                SELECT COUNT(*)
                FROM analytics.order_summary
                WHERE customer_state = 'SP'
            """)
        ).scalar_one()

    app = AppTest.from_file(
        str(BASE_DIR / "app.py"),
        default_timeout=60
    )

    app.run()

    app.sidebar.multiselect[0].set_value(
        ["SP"]
    ).run()

    assert not app.exception

    order_metric = next(
        metric
        for metric in app.metric
        if metric.label == "Total Orders"
    )

    assert order_metric.value == f"{expected:,}"