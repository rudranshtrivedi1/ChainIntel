
# ChainIntel

## Supply Chain & Operations Intelligence System

An end-to-end data analytics and business intelligence project built using real historical e-commerce data.

Developed by Rudransh Trivedi.

## Project Overview

ChainIntel analyses marketplace sales, fulfilment performance,
freight charges, seller performance, customer satisfaction
and historical demand using an integrated analytics pipeline.

The project demonstrates practical applications of Python,
PostgreSQL, advanced SQL, statistical forecasting and
interactive business intelligence.

## Dataset

Source: Olist Brazilian E-Commerce Public Dataset

https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

Historical period: September 2016 to October 2018.

- 9 original datasets
- 1,550,922 raw records
- 1,289,091 processed records
- 261,831 duplicate geolocation records removed
- 99,441 orders
- 96,096 unique customers
- 32,951 products
- 3,095 sellers

The original dataset is distributed under CC BY-NC-SA 4.0.
Source attribution and relevant license conditions apply
to dataset adaptations. Raw data is not included in this
repository.

## Technology Stack

- Python 3.12
- PostgreSQL 17
- SQL
- Pandas
- NumPy
- Matplotlib
- Statsmodels
- Scikit-learn
- SQLAlchemy
- Streamlit
- Plotly
- Pytest
- Git

## Architecture

Raw CSV datasets
    -> Python Data Profiling
    -> Data Validation
    -> ETL and Feature Engineering
    -> PostgreSQL Data Warehouse
    -> SQL Business Analysis
    -> Statistical Forecasting
    -> Interactive Streamlit Dashboard

## Business Analysis

The project implements 25 business-driven SQL queries
covering:

- Merchandise sales and order volume
- Month-over-month growth
- Regional delivery performance
- Seller-associated operational risks
- Freight charge efficiency
- Customer satisfaction
- Repeat purchasing and customer cohorts
- Fulfilment bottlenecks
- Delivery route performance

Advanced SQL concepts include CTEs, window functions,
ranking, conditional aggregation, rolling averages
and relational joins.

## Verified Business Findings

| Metric | Result |
|---|---:|
| Merchandise Sales | R$ 13,221,498.11 |
| Total Orders | 99,441 |
| Delivered Orders | 96,478 |
| Average Order Value | R$ 137.04 |
| On-Time Delivery Rate | 93.23% |
| Average Delivery Duration | 12.56 days |
| Late Orders | 6,534 |
| Cancellation Rate | 0.63% |

On-time delivery calculations use 96,470 eligible orders.

Merchandise sales represent recorded transaction values,
not the marketplace's recognised accounting revenue.

## Demand Forecasting

Three forecasting models were compared:

- Naive Forecast
- Four-Week Moving Average
- Holt's Damped Trend

The model was selected through rolling-origin
cross-validation.

Selected model: Naive Forecast

Holdout performance:

- WAPE: 12.14%
- RMSE: 264.73 orders
- Forecast bias: -213.75 orders per week

Forecast horizon: Four weeks

The experiment uses historical observations through
19 August 2018. It is not a live demand prediction.

## Interactive Dashboard

The Streamlit application provides five analytical pages:

1. Executive Overview
2. Logistics Intelligence
3. Seller Intelligence
4. Customer Intelligence
5. Demand Forecasting

Features include dynamic date and state filters,
interactive Plotly charts, analytical KPI cards,
seller performance analysis and forecast comparisons.

## Automated Testing

The project includes 11 automated integration and
application tests.

Verified local result: 11 passed in 6.51 seconds.

Tests cover database row counts, order-level view
integrity, merchandise sales, delivery metrics,
forecast output, dashboard navigation and filtering.

## Installation

Requirements: Python 3.12 and a local PostgreSQL 17 server.
The scripts currently use a PostgreSQL Unix socket
at /tmp, as configured on the development Mac.

Download the nine original Olist CSV files into data/raw/.

Create a virtual environment:

    python3.12 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

On a new installation, create the database:

    createdb chainintel

Run the analytical pipeline:

    python src/profile_data.py
    python src/validate_data.py
    python src/clean_data.py

    psql -d chainintel -v ON_ERROR_STOP=1 \
      --single-transaction -f sql/01_create_tables.sql

    python src/load_data.py

    psql -d chainintel -v ON_ERROR_STOP=1 \
      -f sql/02_analytics_views.sql

    psql -d chainintel -v ON_ERROR_STOP=1 \
      -f sql/03_business_analysis.sql

    psql -d chainintel -v ON_ERROR_STOP=1 \
      -f sql/04_advanced_analysis.sql

    python src/forecast.py
    python src/visualize_data.py

Run automated tests:

    python -m pytest tests/ -v

Launch the application:

    streamlit run app.py --server.address 127.0.0.1

Open http://localhost:8501 in a browser.

The loader prevents accidental duplicate imports.
For a fresh reproduction, use an empty database.

## Limitations

- Historical dataset, not real-time operational data.
- No warehouse inventory balances or procurement costs.
- Seller-associated delays do not prove seller fault.
- Observed customer satisfaction relationships do not
  establish causation.
- Forecasting provides point predictions, not validated
  prediction intervals.
- No real-world cost savings or operational improvements
  have been implemented or measured.
- The Power BI version is planned but not completed.

## Author

Rudransh Trivedi

BCA | Data Analytics | Business Intelligence

## Dashboard Screenshots

### Executive Overview
![Executive Overview](docs/screenshots/01_executive_overview.png)

### Logistics Intelligence
![Logistics Intelligence](docs/screenshots/02_logistics_intelligence.png)

### Seller Intelligence
![Seller Intelligence](docs/screenshots/03_seller_intelligence.png)

### Customer Intelligence
![Customer Intelligence](docs/screenshots/04_customer_intelligence.png)

### Demand Forecasting
![Demand Forecasting](docs/screenshots/05_demand_forecasting.png)
## Cloud Demo Data

The four published forecasting CSV files contain derived
weekly order totals, model forecasts and evaluation metrics
from the Olist Brazilian E-Commerce Public Dataset.

Source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

The derived forecasting data is shared under CC BY-NC-SA 4.0:
https://creativecommons.org/licenses/by-nc-sa/4.0/

This demonstration is intended for non-commercial,
educational and portfolio purposes.
