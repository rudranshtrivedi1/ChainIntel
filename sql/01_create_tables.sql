-- ChainIntel Database Schema

CREATE SCHEMA IF NOT EXISTS warehouse;
CREATE SCHEMA IF NOT EXISTS analytics;


-- 1. Customer dimension

CREATE TABLE IF NOT EXISTS warehouse.dim_customer (
    customer_id VARCHAR(32) PRIMARY KEY,
    customer_unique_id VARCHAR(32) NOT NULL,
    customer_zip_code_prefix VARCHAR(5),
    customer_city TEXT,
    customer_state VARCHAR(2),
    customer_order_count INTEGER,
    repeat_customer_flag BOOLEAN
);


-- 2. Seller dimension

CREATE TABLE IF NOT EXISTS warehouse.dim_seller (
    seller_id VARCHAR(32) PRIMARY KEY,
    seller_zip_code_prefix VARCHAR(5),
    seller_city TEXT,
    seller_state VARCHAR(2)
);


-- 3. Product dimension

CREATE TABLE IF NOT EXISTS warehouse.dim_product (
    product_id VARCHAR(32) PRIMARY KEY,
    product_category_name TEXT,
    product_name_lenght NUMERIC,
    product_description_lenght NUMERIC,
    product_photos_qty NUMERIC,
    product_weight_g NUMERIC,
    product_length_cm NUMERIC,
    product_height_cm NUMERIC,
    product_width_cm NUMERIC,
    product_category_english TEXT,
    category_translation_missing BOOLEAN,
    product_volume_cm3 NUMERIC
);


-- 4. Orders fact table

CREATE TABLE IF NOT EXISTS warehouse.fact_orders (
    order_id VARCHAR(32) PRIMARY KEY,

    customer_id VARCHAR(32)
        REFERENCES warehouse.dim_customer(customer_id),

    order_status TEXT,
    order_purchase_timestamp TIMESTAMP NOT NULL,
    order_approved_at TIMESTAMP,
    order_delivered_carrier_date TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP,

    delivery_eligible BOOLEAN,
    delivery_days NUMERIC,
    approval_time_hours NUMERIC,
    processing_days NUMERIC,
    transit_days NUMERIC,
    delay_days INTEGER,
    late_delivery BOOLEAN,

    order_date DATE,
    order_year INTEGER,
    order_month INTEGER,
    order_day TEXT,
    order_week DATE
);


-- 5. Order items fact table

CREATE TABLE IF NOT EXISTS warehouse.fact_order_items (
    order_id VARCHAR(32)
        REFERENCES warehouse.fact_orders(order_id),

    order_item_id INTEGER,

    product_id VARCHAR(32)
        REFERENCES warehouse.dim_product(product_id),

    seller_id VARCHAR(32)
        REFERENCES warehouse.dim_seller(seller_id),

    shipping_limit_date TIMESTAMP,

    price NUMERIC(12,2) CHECK (price >= 0),
    freight_value NUMERIC(12,2)
        CHECK (freight_value >= 0),

    item_total_value NUMERIC(12,2),
    freight_to_price_ratio NUMERIC,

    PRIMARY KEY (order_id, order_item_id)
);


-- 6. Payments fact table

CREATE TABLE IF NOT EXISTS warehouse.fact_payments (
    order_id VARCHAR(32)
        REFERENCES warehouse.fact_orders(order_id),

    payment_sequential INTEGER,
    payment_type TEXT,
    payment_installments INTEGER,

    payment_value NUMERIC(12,2)
        CHECK (payment_value >= 0),

    PRIMARY KEY (order_id, payment_sequential)
);


-- 7. Reviews fact table

CREATE TABLE IF NOT EXISTS warehouse.fact_reviews (
    review_record_id BIGINT PRIMARY KEY,
    review_id VARCHAR(32),

    order_id VARCHAR(32)
        REFERENCES warehouse.fact_orders(order_id),

    review_score INTEGER
        CHECK (review_score BETWEEN 1 AND 5),

    review_comment_title TEXT,
    review_comment_message TEXT,
    review_creation_date TIMESTAMP,
    review_answer_timestamp TIMESTAMP,
    satisfaction_category TEXT
);


-- 8. Geographical reference table

CREATE TABLE IF NOT EXISTS warehouse.dim_geolocation (
    geo_id BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    geolocation_zip_code_prefix VARCHAR(5),
    geolocation_lat DOUBLE PRECISION,
    geolocation_lng DOUBLE PRECISION,
    geolocation_city TEXT,
    geolocation_state VARCHAR(2)
);


-- 9. Category translation table

CREATE TABLE IF NOT EXISTS warehouse.category_translation (
    product_category_name TEXT PRIMARY KEY,
    product_category_name_english TEXT
);


-- Indexes for frequently used analytical joins

CREATE INDEX IF NOT EXISTS idx_orders_customer
ON warehouse.fact_orders(customer_id);

CREATE INDEX IF NOT EXISTS idx_orders_date
ON warehouse.fact_orders(order_date);

CREATE INDEX IF NOT EXISTS idx_items_product
ON warehouse.fact_order_items(product_id);

CREATE INDEX IF NOT EXISTS idx_items_seller
ON warehouse.fact_order_items(seller_id);

CREATE INDEX IF NOT EXISTS idx_reviews_order
ON warehouse.fact_reviews(order_id);

CREATE INDEX IF NOT EXISTS idx_geo_zip
ON warehouse.dim_geolocation(
    geolocation_zip_code_prefix
);