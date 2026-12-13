from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from ninja import Router
from .models import (
    DimensionCustomer, DimensionProduct, DimensionDate, FactOrder,
    DimensionCampaign, DimensionContact, FactCampaignPerformance,
    FactCustomerEmailList, FactCustomerMetrics,
)
from .schemas import (
    CustomerOut, ProductOut, DateOut, OrderOut,
    SalesQueryIn, SalesQueryOut, SalesRowOut, 
    CampaignOut, ContactOut, CampaignPerformanceOut,
    CustomerEmailListOut, CustomerMetricsOut, CampaignQueryIn,
    CampaignPerformanceQueryIn, CustomerMetricsQueryIn, SummaryOut,
)

router = Router()


@router.get("/customers", response=list[CustomerOut])
def list_customers(request):
    return DimensionCustomer.objects.all()


@router.get("/products", response=list[ProductOut])
def list_products(request):
    return DimensionProduct.objects.all()


@router.get("/dates", response=list[DateOut])
def list_dates(request):
    return DimensionDate.objects.all()


@router.get("/orders", response=list[OrderOut])
def list_orders(request):
    return FactOrder.objects.select_related("customer_key", "product_key", "date_key").all()


@router.post("/sales/query", response=SalesQueryOut)
def sales_query(request, payload: SalesQueryIn):
    qs = FactOrder.objects.select_related("customer_key", "product_key", "date_key").all()

    if payload.start_date:
        qs = qs.filter(date_key__date_value__gte=payload.start_date)
    if payload.end_date:
        qs = qs.filter(date_key__date_value__lte=payload.end_date)
    if payload.customer_id:
        qs = qs.filter(customer_key__customer_id=payload.customer_id)
    if payload.product_id:
        qs = qs.filter(product_key__product_id=payload.product_id)
    if payload.category:
        qs = qs.filter(product_key__category=payload.category)
    if payload.country:
        qs = qs.filter(customer_key__country=payload.country)

    qs = qs.annotate(
        revenue=ExpressionWrapper(
            F("quantity") * F("unit_price"),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        )
    )

    rows = (
        qs.values(*[
            f"date_key__{g}" if g in {"year", "month", "day", "quarter", "day_of_week", "week_of_year"}
            else g
            for g in payload.group_by
        ])
        .annotate(
            revenue=Sum("revenue"),
            units=Sum("quantity"),
        )
        .order_by()
    )

    out_rows = []
    for row in rows[payload.offset: payload.offset + payload.limit]:
        group = {}
        for g in payload.group_by:
            key = f"date_key__{g}" if g in {"year", "month", "day", "quarter", "day_of_week", "week_of_year"} else g
            group[g] = row.get(key)
        out_rows.append(
            SalesRowOut(
                group=group,
                revenue=row["revenue"] or 0,
                units=row["units"] or 0,
            )
        )

    return SalesQueryOut(rows=out_rows, total_rows=rows.count())



@router.get("/campaigns", response=list[CampaignOut])
def list_campaigns(request):
    return DimensionCampaign.objects.all()


@router.get("/contacts", response=list[ContactOut])
def list_contacts(request):
    return DimensionContact.objects.all()


@router.get("/campaign-performance", response=list[CampaignPerformanceOut])
def list_campaign_performance(request):
    return FactCampaignPerformance.objects.all()


@router.get("/email-lists", response=list[CustomerEmailListOut])
def list_email_lists(request):
    return FactCustomerEmailList.objects.all()


@router.get("/customer-metrics", response=list[CustomerMetricsOut])
def list_customer_metrics(request):
    return FactCustomerMetrics.objects.all()


@router.post("/campaigns/query", response=list[CampaignOut])
def query_campaigns(request, payload: CampaignQueryIn):
    qs = DimensionCampaign.objects.all()
    if payload.campaign_id is not None:
        qs = qs.filter(campaign_id=payload.campaign_id)
    if payload.campaign_name:
        qs = qs.filter(campaign_name__icontains=payload.campaign_name)
    if payload.channel:
        qs = qs.filter(channel__iexact=payload.channel)
    if payload.region:
        qs = qs.filter(region__iexact=payload.region)
    return qs


@router.post("/campaign-performance/query", response=list[CampaignPerformanceOut])
def query_campaign_performance(request, payload: CampaignPerformanceQueryIn):
    qs = FactCampaignPerformance.objects.all()
    if payload.campaign_key is not None:
        qs = qs.filter(campaign_key=payload.campaign_key)
    if payload.start_date_key is not None:
        qs = qs.filter(start_date_key__gte=payload.start_date_key)
    if payload.end_date_key is not None:
        qs = qs.filter(end_date_key__lte=payload.end_date_key)
    return qs


@router.post("/customer-metrics/query", response=list[CustomerMetricsOut])
def query_customer_metrics(request, payload: CustomerMetricsQueryIn):
    qs = FactCustomerMetrics.objects.all()
    if payload.customer_key is not None:
        qs = qs.filter(customer_key=payload.customer_key)
    if payload.segment:
        qs = qs.filter(segment__iexact=payload.segment)
    if payload.snapshot_date_key is not None:
        qs = qs.filter(snapshot_date_key=payload.snapshot_date_key)
    return qs
