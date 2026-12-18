-- ChainIntel: Order-level analytical view

CREATE OR REPLACE VIEW analytics.order_summary AS

WITH item_summary AS (

    SELECT
        order_id,
        COUNT(*) AS total_items,
        COUNT(DISTINCT seller_id) AS total_sellers,
        SUM(price) AS merchandise_sales,
        SUM(freight_value) AS freight_charges

    FROM warehouse.fact_order_items

    GROUP BY order_id

),

payment_summary AS (

    SELECT
        order_id,
        SUM(payment_value) AS total_payment

    FROM warehouse.fact_payments

    GROUP BY order_id

),

review_summary AS (

    SELECT
        order_id,
        COUNT(*) AS total_reviews,
        AVG(review_score) AS average_review_score

    FROM warehouse.fact_reviews

    GROUP BY order_id

)

SELECT
    o.order_id,
    o.order_status,
    o.order_date,
    o.order_year,
    o.order_month,
    o.order_week,

    c.customer_unique_id,
    c.customer_city,
    c.customer_state,

    o.delivery_days,
    o.processing_days,
    o.transit_days,
    o.delay_days,
    o.delivery_eligible,
    o.late_delivery,

    COALESCE(i.total_items, 0) AS total_items,
    COALESCE(i.total_sellers, 0) AS total_sellers,

    i.merchandise_sales,
    i.freight_charges,

    p.total_payment,

    COALESCE(r.total_reviews, 0) AS total_reviews,
    r.average_review_score

FROM warehouse.fact_orders o

LEFT JOIN warehouse.dim_customer c
    ON o.customer_id = c.customer_id

LEFT JOIN item_summary i
    ON o.order_id = i.order_id

LEFT JOIN payment_summary p
    ON o.order_id = p.order_id

LEFT JOIN review_summary r
    ON o.order_id = r.order_id;