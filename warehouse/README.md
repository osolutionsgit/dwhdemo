                           +------------------+
                           |   dim_campaigns  |
                           |------------------|
                           | PK campaign_key  |
                           | campaign_id      |
                           | campaign_name    |
                           | channel          |
                           | region           |
                           | budget_usd       |
                           +--------+---------+
                                    |
                                    | FK campaign_key
                                    |
+------------------+     +----------v-----------+     +------------------+
|    dim_dates     |<----| fact_campaign_perf   |---->|   dim_dates      |
|------------------|     |---------------------|     |------------------|
| PK date_key      |     | PK campaign_perf_key |     | PK date_key      |
| date_value       |     | FK campaign_key      |     | date_value       |
| year             |     | FK start_date_key    |     | year             |
| month            |     | FK end_date_key      |     | month            |
| day              |     | impressions          |     | day              |
| quarter          |     | clicks               |     | quarter          |
| day_of_week      |     | conversions          |     | day_of_week      |
| week_of_year     |     | revenue_usd          |     | week_of_year     |
| is_weekend       |     +---------------------+     | is_weekend       |
+------------------+                                   +------------------+

+------------------+          +-----------------------+          +------------------+
|   dim_contacts   |<---------| fact_customer_email   |--------->|   dim_dates      |
|------------------|          | list                  |          |------------------|
| PK contact_key   |          |-----------------------|          | PK date_key      |
| email_id         |          | PK email_list_key     |          | date_value       |
| email_address    |          | FK contact_key        |          | year             |
| customer_key     |          | list_name             |          | month            |
| customer_id      |          | FK subscribed_date_key|          | day              |
| is_subscribed    |          | total_emails_sent     |          | quarter          |
| unsubscribe_date |          | total_opens           |          | day_of_week      |
+------------------+          | total_clicks          |          | week_of_year     |
                              +-----------------------+          | is_weekend       |
                                                                  +------------------+

+------------------+          +------------------------+          +------------------+
|  dim_customers   |<---------| fact_customer_metrics  |--------->|   dim_dates      |
|------------------|          |------------------------|          |------------------|
| PK customer_key  |          | PK customer_metrics_key|          | PK date_key      |
| customer_id      |          | FK customer_key        |          | date_value       |
| first_name       |          | segment                |          | year             |
| last_name        |          | lifetime_value_usd     |          | month            |
| email            |          | purchase_frequency     |          | day              |
| phone            |          | days_since_last_purchase|         | quarter          |
| country          |          | avg_order_value_usd    |          | day_of_week      |
+------------------+          | email_engagement_score |          | week_of_year     |
                              | churn_risk_score       |          | is_weekend       |
                              | predicted_next_purchase_days |    +------------------+
                              | FK snapshot_date_key   |
                              +------------------------+

+------------------+          +------------------+          +------------------+
|  dim_customers   |<---------|    fact_orders   |--------->|   dim_products   |
|------------------|          |------------------|          |------------------|
| PK customer_key  |          | PK order_fact_key|          | PK product_key   |
| customer_id      |          | order_id         |          | product_id       |
| first_name       |          | order_item_id    |          | product_name     |
| last_name        |          | FK customer_key  |          | category         |
| email            |          | FK product_key   |          | price            |
| phone            |          | FK date_key      |          +------------------+
| country          |          | quantity         |
+------------------+          | unit_price       |
                              | line_total       |
                              | order_status     |
                              +------------------+

+------------------+
|   dw_load_log    |
|------------------|
| PK load_log_id   |
| table_name       |
| last_loaded_at   |
| max_source_ts    |
| row_count        |
| load_type        |
| loaded_at        |
+------------------+
