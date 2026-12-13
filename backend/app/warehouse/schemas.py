from decimal import Decimal
from datetime import date, datetime
from ninja import ModelSchema, Schema
from typing import List, Optional

from .models import (
    DimensionCustomer,
    DimensionProduct,
    DimensionDate,
    FactOrder,
    DimensionCampaign,
    DimensionContact,
    FactCampaignPerformance,
    FactCustomerEmailList,
    FactCustomerMetrics
)


class CustomerOut(ModelSchema):
    class Meta:
        model = DimensionCustomer
        fields = [
            "customer_key",
            "customer_id",
            "first_name",
            "last_name",
            "email",
            "phone",
            "country",
            "dw_created_at",
            "dw_updated_at",
        ]


class ProductOut(ModelSchema):
    class Meta:
        model = DimensionProduct
        fields = [
            "product_key",
            "product_id",
            "product_name",
            "category",
            "price",
            "dw_created_at",
            "dw_updated_at",
        ]


class DateOut(ModelSchema):
    class Meta:
        model = DimensionDate
        fields = [
            "date_key",
            "date_value",
            "year",
            "month",
            "day",
            "quarter",
            "day_of_week",
            "week_of_year",
            "is_weekend",
        ]


class OrderOut(ModelSchema):
    class Meta:
        model = FactOrder
        fields = [
            "order_fact_key",
            "order_id",
            "order_item_id",
            "customer_key",
            "product_key",
            "date_key",
            "quantity",
            "unit_price",
            "line_total",
            "order_status",
            "dw_created_at",
            "dw_updated_at",
        ]


class SalesQueryIn(Schema):
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    customer_id: Optional[int] = None
    product_id: Optional[int] = None
    category: Optional[str] = None
    country: Optional[str] = None
    group_by: List[str] = ["year", "month"]
    metrics: List[str] = ["revenue", "units"]
    limit: int = 100
    offset: int = 0


class SalesRowOut(Schema):
    group: dict
    revenue: Decimal
    units: int


class SalesQueryOut(Schema):
    rows: List[SalesRowOut]
    total_rows: int

class CampaignOut(ModelSchema):
    class Meta:
        model = DimensionCampaign
        fields = [
            "campaign_key",
            "campaign_id",
            "campaign_name",
            "channel",
            "region",
            "budget_usd",
        ]


class ContactOut(ModelSchema):
    class Meta:
        model = DimensionContact
        fields = [
            "contact_key",
            "email_id",
            "email_address",
            "customer_key",
            "customer_id",
            "is_subscribed",
            "unsubscribe_date",
        ]


class CampaignPerformanceOut(ModelSchema):
    class Meta:
        model = FactCampaignPerformance
        fields = [
            "campaign_performance_key",
            "campaign_key",
            "start_date_key",
            "end_date_key",
            "impressions",
            "clicks",
            "conversions",
            "revenue_usd",
        ]


class CustomerEmailListOut(ModelSchema):
    class Meta:
        model = FactCustomerEmailList
        fields = [
            "email_list_key",
            "contact_key",
            "list_name",
            "subscribed_date_key",
            "total_emails_sent",
            "total_opens",
            "total_clicks",
        ]


class CustomerMetricsOut(ModelSchema):
    class Meta:
        model = FactCustomerMetrics
        fields = [
            "customer_metrics_key",
            "customer_key",
            "segment",
            "lifetime_value_usd",
            "purchase_frequency",
            "days_since_last_purchase",
            "avg_order_value_usd",
            "email_engagement_score",
            "churn_risk_score",
            "predicted_next_purchase_days",
            "snapshot_date_key",
        ]


class CampaignQueryIn(Schema):
    campaign_id: Optional[int] = None
    campaign_name: Optional[str] = None
    channel: Optional[str] = None
    region: Optional[str] = None


class CampaignPerformanceQueryIn(Schema):
    campaign_key: Optional[int] = None
    start_date_key: Optional[int] = None
    end_date_key: Optional[int] = None


class CustomerMetricsQueryIn(Schema):
    customer_key: Optional[int] = None
    segment: Optional[str] = None
    snapshot_date_key: Optional[int] = None


class SummaryOut(Schema):
    count: int

