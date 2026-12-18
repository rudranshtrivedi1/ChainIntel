-- ==================================================
-- CHAININTEL - BUSINESS ANALYSIS
-- ==================================================


-- Q1. What is the total order volume?

SELECT
    COUNT(*) AS total_orders,

    COUNT(*) FILTER (
        WHERE order_status = 'delivered'
    ) AS delivered_orders,

    COUNT(*) FILTER (
        WHERE order_status = 'canceled'
    ) AS cancelled_orders

FROM analytics.order_summary;


-- Q2. What is the total delivered merchandise value?

SELECT
    ROUND(SUM(merchandise_sales), 2)
        AS total_merchandise_sales,

    ROUND(SUM(freight_charges), 2)
        AS total_freight_charges,

    ROUND(AVG(merchandise_sales), 2)
        AS average_order_value

FROM analytics.order_summary

WHERE order_status = 'delivered';


-- Q3. What is the cancellation rate?

SELECT
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE order_status = 'canceled'
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS cancellation_rate

FROM analytics.order_summary;


-- Q4. What is the on-time delivery rate?

SELECT
    COUNT(*) AS eligible_deliveries,

    COUNT(*) FILTER (
        WHERE late_delivery IS FALSE
    ) AS on_time_orders,

    COUNT(*) FILTER (
        WHERE late_delivery IS TRUE
    ) AS late_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE late_delivery IS FALSE
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS on_time_delivery_rate

FROM analytics.order_summary

WHERE delivery_eligible IS TRUE;


-- Q5. What is the average delivery duration?

SELECT
    ROUND(AVG(delivery_days), 2)
        AS average_delivery_days,

    ROUND(
        PERCENTILE_CONT(0.5)
        WITHIN GROUP (
            ORDER BY delivery_days
        )::NUMERIC,
        2
    ) AS median_delivery_days,

    ROUND(
        PERCENTILE_CONT(0.9)
        WITHIN GROUP (
            ORDER BY delivery_days
        )::NUMERIC,
        2
    ) AS p90_delivery_days

FROM analytics.order_summary

WHERE delivery_days IS NOT NULL;


-- Q6. Which states generate the highest
-- delivered merchandise sales?

SELECT
    customer_state,

    COUNT(*) AS delivered_orders,

    ROUND(SUM(merchandise_sales), 2)
        AS merchandise_sales

FROM analytics.order_summary

WHERE order_status = 'delivered'

GROUP BY customer_state

ORDER BY merchandise_sales DESC

LIMIT 10;


-- Q7. Which product categories generate
-- the highest merchandise sales?

SELECT
    p.product_category_english AS category,

    COUNT(*) AS items_sold,

    ROUND(SUM(i.price), 2)
        AS merchandise_sales

FROM warehouse.fact_order_items i

JOIN warehouse.dim_product p
    ON i.product_id = p.product_id

JOIN warehouse.fact_orders o
    ON i.order_id = o.order_id

WHERE o.order_status = 'delivered'

GROUP BY p.product_category_english

ORDER BY merchandise_sales DESC

LIMIT 10;


-- Q8. Monthly delivered merchandise sales

SELECT
    DATE_TRUNC('month', order_date)::DATE
        AS month,

    COUNT(*) AS delivered_orders,

    ROUND(SUM(merchandise_sales), 2)
        AS merchandise_sales,

    ROUND(AVG(merchandise_sales), 2)
        AS average_order_value

FROM analytics.order_summary

WHERE order_status = 'delivered'

GROUP BY 1

ORDER BY 1;


-- Q9. How is delivery performance associated
-- with customer satisfaction?

SELECT
    CASE
        WHEN late_delivery IS TRUE
            THEN 'Late delivery'
        ELSE 'On-time delivery'
    END AS delivery_performance,

    COUNT(*) AS reviewed_orders,

    ROUND(AVG(average_review_score), 2)
        AS average_review_score

FROM analytics.order_summary

WHERE delivery_eligible IS TRUE
    AND average_review_score IS NOT NULL

GROUP BY 1

ORDER BY average_review_score DESC;


-- Q10. Which states have the poorest
-- delivery performance?

SELECT
    customer_state,

    COUNT(*) AS eligible_deliveries,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE late_delivery IS TRUE
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS late_delivery_rate

FROM analytics.order_summary

WHERE delivery_eligible IS TRUE

GROUP BY customer_state

HAVING COUNT(*) >= 100

ORDER BY late_delivery_rate DESC;