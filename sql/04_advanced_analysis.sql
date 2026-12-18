-- ==================================================
-- CHAININTEL - ADVANCED BUSINESS ANALYTICS
-- ==================================================


-- Q11. Month-over-month merchandise sales growth

WITH monthly_sales AS (

    SELECT
        DATE_TRUNC('month', order_date)::DATE AS month,
        SUM(merchandise_sales) AS sales

    FROM analytics.order_summary

    WHERE order_status = 'delivered'
        AND order_date >= '2017-01-01'
        AND order_date < '2018-09-01'

    GROUP BY 1

),

growth AS (

    SELECT
        month,
        sales,

        LAG(sales) OVER (
            ORDER BY month
        ) AS previous_month_sales

    FROM monthly_sales

)

SELECT
    month,
    ROUND(sales, 2) AS sales,

    ROUND(
        100.0 * (sales - previous_month_sales)
        / NULLIF(previous_month_sales, 0),
        2
    ) AS growth_percentage

FROM growth

ORDER BY month;


-- Q12. Three-month rolling average order volume

WITH monthly_orders AS (

    SELECT
        DATE_TRUNC('month', order_date)::DATE AS month,
        COUNT(*) AS orders

    FROM analytics.order_summary

    WHERE order_date >= '2017-01-01'
        AND order_date < '2018-09-01'

    GROUP BY 1

)

SELECT
    month,
    orders,

    ROUND(
        AVG(orders) OVER (
            ORDER BY month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS rolling_average

FROM monthly_orders

ORDER BY month;


-- Q13. Rank product categories by merchandise sales

WITH category_sales AS (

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

)

SELECT
    category,
    ROUND(sales, 2) AS sales,

    DENSE_RANK() OVER (
        ORDER BY sales DESC
    ) AS category_rank

FROM category_sales

ORDER BY category_rank;


-- Q14. Contribution of the top 20% of sellers

WITH seller_sales AS (

    SELECT
        i.seller_id,
        SUM(i.price) AS sales

    FROM warehouse.fact_order_items i

    JOIN warehouse.fact_orders o
        ON i.order_id = o.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY i.seller_id

),

ranked_sellers AS (

    SELECT
        seller_id,
        sales,

        ROW_NUMBER() OVER (
            ORDER BY sales DESC, seller_id
        ) AS seller_rank,

        COUNT(*) OVER () AS total_sellers

    FROM seller_sales

)

SELECT
    ROUND(SUM(sales), 2) AS total_sales,

    ROUND(
        SUM(sales) FILTER (
            WHERE seller_rank <= CEIL(total_sellers * 0.20)
        ),
        2
    ) AS top_20_percent_sales,

    ROUND(
        100.0 * SUM(sales) FILTER (
            WHERE seller_rank <= CEIL(total_sellers * 0.20)
        ) / NULLIF(SUM(sales), 0),
        2
    ) AS sales_contribution_percentage

FROM ranked_sellers;


-- Q15. Identify high-volume sellers associated
-- with high late-delivery rates

WITH seller_orders AS (

    SELECT DISTINCT
        seller_id,
        order_id

    FROM warehouse.fact_order_items

)

SELECT
    s.seller_id,

    COUNT(*) AS eligible_orders,

    COUNT(*) FILTER (
        WHERE o.late_delivery IS TRUE
    ) AS late_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE o.late_delivery IS TRUE
        ) / COUNT(*),
        2
    ) AS late_rate

FROM seller_orders s

JOIN warehouse.fact_orders o
    ON s.order_id = o.order_id

WHERE o.delivery_eligible IS TRUE

GROUP BY s.seller_id

HAVING COUNT(*) >= 30

ORDER BY late_orders DESC

LIMIT 20;


-- Q16. Rank sellers by sales within each state

WITH sales_by_seller AS (

    SELECT
        s.seller_id,
        s.seller_state,
        SUM(i.price) AS sales

    FROM warehouse.fact_order_items i

    JOIN warehouse.dim_seller s
        ON i.seller_id = s.seller_id

    JOIN warehouse.fact_orders o
        ON i.order_id = o.order_id

    WHERE o.order_status = 'delivered'

    GROUP BY s.seller_id, s.seller_state

),

ranked AS (

    SELECT
        *,

        ROW_NUMBER() OVER (
            PARTITION BY seller_state
            ORDER BY sales DESC, seller_id
        ) AS state_rank

    FROM sales_by_seller

)

SELECT
    seller_state,
    seller_id,
    ROUND(sales, 2) AS sales,
    state_rank

FROM ranked

WHERE state_rank <= 3

ORDER BY seller_state, state_rank;


-- Q17. Product categories with expensive freight

SELECT
    p.product_category_english AS category,

    COUNT(*) AS total_items,

    ROUND(SUM(i.price), 2) AS sales,

    ROUND(SUM(i.freight_value), 2)
        AS freight_charges,

    ROUND(
        100.0 * SUM(i.freight_value)
        / NULLIF(SUM(i.price), 0),
        2
    ) AS freight_to_sales_percentage

FROM warehouse.fact_order_items i

JOIN warehouse.dim_product p
    ON i.product_id = p.product_id

JOIN warehouse.fact_orders o
    ON i.order_id = o.order_id

WHERE o.order_status = 'delivered'

GROUP BY 1

HAVING COUNT(*) >= 100

ORDER BY freight_to_sales_percentage DESC

LIMIT 15;


-- Q18. Repeat-customer rate

WITH customer_orders AS (

    SELECT
        customer_unique_id,
        COUNT(*) AS order_count

    FROM analytics.order_summary

    GROUP BY customer_unique_id

)

SELECT
    COUNT(*) AS unique_customers,

    COUNT(*) FILTER (
        WHERE order_count > 1
    ) AS repeat_customers,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE order_count > 1
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS repeat_customer_rate

FROM customer_orders;


-- Q19. Customer cohort analysis

WITH activities AS (

    SELECT DISTINCT
        customer_unique_id,

        DATE_TRUNC(
            'month',
            order_date
        )::DATE AS activity_month

    FROM analytics.order_summary

    WHERE order_status = 'delivered'

),

cohorts AS (

    SELECT
        customer_unique_id,
        activity_month,

        MIN(activity_month) OVER (
            PARTITION BY customer_unique_id
        ) AS cohort_month

    FROM activities

),

retention AS (

    SELECT
        cohort_month,
        activity_month,

        COUNT(DISTINCT customer_unique_id)
            AS active_customers

    FROM cohorts

    GROUP BY cohort_month, activity_month

)

SELECT
    cohort_month,
    activity_month,
    active_customers,

    ROUND(
        100.0 * active_customers
        / NULLIF(
            FIRST_VALUE(active_customers) OVER (
                PARTITION BY cohort_month
                ORDER BY activity_month
            ), 0
        ),
        2
    ) AS retention_percentage

FROM retention

ORDER BY cohort_month, activity_month;


-- Q20. High-delay delivery routes

WITH delivery_routes AS (

    SELECT DISTINCT
        i.order_id,
        s.seller_state,
        o.customer_state,
        o.late_delivery

    FROM warehouse.fact_order_items i

    JOIN warehouse.dim_seller s
        ON i.seller_id = s.seller_id

    JOIN analytics.order_summary o
        ON i.order_id = o.order_id

    WHERE o.delivery_eligible IS TRUE

)

SELECT
    seller_state,
    customer_state,

    COUNT(*) AS eligible_orders,

    COUNT(*) FILTER (
        WHERE late_delivery IS TRUE
    ) AS late_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE late_delivery IS TRUE
        ) / COUNT(*),
        2
    ) AS late_rate

FROM delivery_routes

GROUP BY seller_state, customer_state

HAVING COUNT(*) >= 100

ORDER BY late_orders DESC

LIMIT 20;


-- Q21. Processing and transit bottlenecks

SELECT
    late_delivery,

    COUNT(*) AS analysed_orders,

    ROUND(AVG(processing_days), 2)
        AS average_processing_days,

    ROUND(AVG(transit_days), 2)
        AS average_transit_days

FROM analytics.order_summary

WHERE delivery_eligible IS TRUE
    AND processing_days IS NOT NULL
    AND transit_days IS NOT NULL

GROUP BY late_delivery;


-- Q22. Rank states by absolute customer impact

SELECT
    customer_state,

    COUNT(*) AS eligible_orders,

    COUNT(*) FILTER (
        WHERE late_delivery IS TRUE
    ) AS affected_orders,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE late_delivery IS TRUE
        ) / COUNT(*),
        2
    ) AS late_rate

FROM analytics.order_summary

WHERE delivery_eligible IS TRUE

GROUP BY customer_state

ORDER BY affected_orders DESC;


-- Q23. Identify weekly order volume changes

WITH weekly_orders AS (

    SELECT
        order_week,
        COUNT(*) AS total_orders

    FROM analytics.order_summary

    WHERE order_week >= '2017-01-02'
        AND order_week < '2018-09-03'

    GROUP BY order_week

),

weekly_changes AS (

    SELECT
        *,

        LAG(total_orders) OVER (
            ORDER BY order_week
        ) AS previous_week_orders

    FROM weekly_orders

)

SELECT
    order_week,
    total_orders,

    ROUND(
        100.0 * (total_orders - previous_week_orders)
        / NULLIF(previous_week_orders, 0),
        2
    ) AS weekly_change_percentage

FROM weekly_changes

ORDER BY order_week;


-- Q24. Customer satisfaction by delay severity

WITH delay_groups AS (

    SELECT
        average_review_score,

        CASE
            WHEN delay_days <= 0 THEN 'On time'
            WHEN delay_days <= 3 THEN '1-3 days late'
            WHEN delay_days <= 7 THEN '4-7 days late'
            ELSE '8+ days late'
        END AS delay_group,

        CASE
            WHEN delay_days <= 0 THEN 1
            WHEN delay_days <= 3 THEN 2
            WHEN delay_days <= 7 THEN 3
            ELSE 4
        END AS group_order

    FROM analytics.order_summary

    WHERE delivery_eligible IS TRUE
        AND average_review_score IS NOT NULL

)

SELECT
    delay_group,

    COUNT(*) AS reviewed_orders,

    ROUND(
        AVG(average_review_score),
        2
    ) AS average_review_score

FROM delay_groups

GROUP BY delay_group, group_order

ORDER BY group_order;


-- Q25. Categorise sellers by service performance

WITH seller_orders AS (

    SELECT DISTINCT
        seller_id,
        order_id

    FROM warehouse.fact_order_items

),

performance AS (

    SELECT
        s.seller_id,

        COUNT(*) AS orders,

        100.0 * COUNT(*) FILTER (
            WHERE o.late_delivery IS TRUE
        ) / COUNT(*) AS late_rate

    FROM seller_orders s

    JOIN warehouse.fact_orders o
        ON s.order_id = o.order_id

    WHERE o.delivery_eligible IS TRUE

    GROUP BY s.seller_id

    HAVING COUNT(*) >= 30

)

SELECT
    seller_id,
    orders,
    ROUND(late_rate, 2) AS late_delivery_rate,

    CASE
        WHEN late_rate >= 15 THEN 'High risk'
        WHEN late_rate >= 8 THEN 'Needs improvement'
        ELSE 'Low observed risk'
    END AS seller_performance_category

FROM performance

ORDER BY late_delivery_rate DESC;