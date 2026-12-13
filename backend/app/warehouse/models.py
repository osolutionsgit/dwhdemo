from django.db import models
from decimal import Decimal


class DimensionCustomer(models.Model):
    """Slowly Changing Dimension (Type 2) - Customer.
    Tracks customer history over time by adding new rows on updates.
    """
    
    customer_key = models.AutoField(primary_key=True)
    customer_id = models.IntegerField(unique=True)  # Business key from operational DB
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.CharField(max_length=255)
    phone = models.CharField(max_length=20, blank=True, null=True)
    country = models.CharField(max_length=2, blank=True, null=True)
    dw_created_at = models.DateTimeField(auto_now_add=True)
    dw_updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = '[warehouse].[dim_customers]'
        managed = False  # Let warehouse migrations manage this
        indexes = [
            models.Index(fields=['customer_id']),
            models.Index(fields=['email']),
        ]
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} (key={self.customer_key})"


class DimensionProduct(models.Model):
    """Product Dimension."""
    
    product_key = models.AutoField(primary_key=True)
    product_id = models.IntegerField(unique=True)  # Business key from operational DB
    product_name = models.CharField(max_length=255)
    category = models.CharField(max_length=100, blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    dw_created_at = models.DateTimeField(auto_now_add=True)
    dw_updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = '[warehouse].[dim_products]'
        managed = False  # Let warehouse migrations manage this
        indexes = [
            models.Index(fields=['product_id']),
            models.Index(fields=['category']),
        ]
    
    def __str__(self):
        return f"{self.product_name} (key={self.product_key})"


class DimensionDate(models.Model):
    """Date Dimension for time-based analysis."""
    
    date_key = models.IntegerField(primary_key=True)  # YYYYMMDD format
    date_value = models.DateField(unique=True)
    year = models.IntegerField(db_index=True)
    month = models.IntegerField()
    day = models.IntegerField()
    quarter = models.IntegerField()
    day_of_week = models.IntegerField()  # 0=Monday, 6=Sunday
    week_of_year = models.IntegerField()
    is_weekend = models.BooleanField(default=False)
    
    class Meta:
        db_table = '[warehouse].[dim_dates]'
        managed = False  # Let warehouse migrations manage this
        indexes = [
            models.Index(fields=['date_value']),
            models.Index(fields=['year', 'month']),
        ]
    
    def __str__(self):
        return f"{self.date_value} (key={self.date_key})"


class FactOrder(models.Model):
    """Order Facts - one row per order item."""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]
    
    order_fact_key = models.AutoField(primary_key=True)
    order_id = models.IntegerField(db_index=True)  # Business key
    order_item_id = models.IntegerField(db_index=True)  # Business key
    customer_key = models.ForeignKey(
        DimensionCustomer,
        on_delete=models.PROTECT,
        db_column='customer_key',
        to_field='customer_key',
        related_name='fact_orders'
    )
    product_key = models.ForeignKey(
        DimensionProduct,
        on_delete=models.PROTECT,
        db_column='product_key',
        to_field='product_key',
        related_name='fact_orders'
    )
    date_key = models.ForeignKey(
        DimensionDate,
        on_delete=models.PROTECT,
        db_column='date_key',
        to_field='date_key',
        related_name='fact_orders'
    )
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    line_total = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    order_status = models.CharField(max_length=50, choices=STATUS_CHOICES)
    dw_created_at = models.DateTimeField(auto_now_add=True)
    dw_updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = '[warehouse].[fact_orders]'
        managed = False  # Let warehouse migrations manage this
        indexes = [
            models.Index(fields=['customer_key']),
            models.Index(fields=['product_key']),
            models.Index(fields=['date_key']),
            models.Index(fields=['order_id']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['order_id', 'order_item_id'],
                name='uq_fact_orders_order_item'
            ),
        ]
    
    def __str__(self):
        return f"FactOrder #{self.order_fact_key}: Order {self.order_id}, Item {self.order_item_id}"


class DWLoadLog(models.Model):
    """Track ETL load history and metadata."""
    
    LOAD_TYPE_CHOICES = [
        ('initial', 'Initial Load'),
        ('incremental', 'Incremental Load'),
        ('reset', 'Reset/Reload'),
    ]
    
    load_log_id = models.AutoField(primary_key=True)
    table_name = models.CharField(max_length=100)
    last_loaded_at = models.DateTimeField(null=True, blank=True)
    max_source_timestamp = models.DateTimeField(null=True, blank=True)
    row_count = models.IntegerField(null=True, blank=True)
    load_type = models.CharField(max_length=20, choices=LOAD_TYPE_CHOICES)
    loaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = '[warehouse].[dw_load_log]'
        managed = False  # Let warehouse migrations manage this
        indexes = [
            models.Index(fields=['table_name']),
            models.Index(fields=['loaded_at']),
        ]
    
    def __str__(self):
        return f"{self.table_name} - {self.load_type} ({self.loaded_at})"

class DimensionCampaign(models.Model):
    campaign_key = models.AutoField(primary_key=True)
    campaign_id = models.IntegerField()
    campaign_name = models.CharField(max_length=255)
    channel = models.CharField(max_length=50)
    region = models.CharField(max_length=100)
    budget_usd = models.DecimalField(max_digits=12, decimal_places=2)
    dw_created_at = models.DateTimeField(null=True, blank=True)
    dw_updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = '[warehouse].[dim_campaigns]'
        managed = False
        indexes = [
            models.Index(fields=['campaign_id']),
            models.Index(fields=['campaign_name']),
        ]

    def __str__(self):
        return f"{self.campaign_name} (key={self.campaign_key})"


class DimensionContact(models.Model):
    contact_key = models.AutoField(primary_key=True)
    email_id = models.IntegerField()
    email_address = models.CharField(max_length=255)
    customer_key = models.IntegerField(null=True, blank=True)
    customer_id = models.IntegerField(null=True, blank=True)
    is_subscribed = models.BooleanField(default=True)
    unsubscribe_date = models.DateTimeField(null=True, blank=True)
    dw_created_at = models.DateTimeField(null=True, blank=True)
    dw_updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = '[warehouse].[dim_contacts]'
        managed = False
        indexes = [
            models.Index(fields=['email_id']),
            models.Index(fields=['email_address']),
            models.Index(fields=['customer_id']),
        ]

    def __str__(self):
        return f"{self.email_address} (key={self.contact_key})"


class FactCampaignPerformance(models.Model):
    campaign_performance_key = models.AutoField(primary_key=True)
    campaign_key = models.IntegerField()
    start_date_key = models.IntegerField()
    end_date_key = models.IntegerField()
    impressions = models.BigIntegerField()
    clicks = models.BigIntegerField()
    conversions = models.BigIntegerField()
    revenue_usd = models.DecimalField(max_digits=14, decimal_places=2)
    dw_created_at = models.DateTimeField(null=True, blank=True)
    dw_updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = '[warehouse].[fact_campaign_performance]'
        managed = False
        indexes = [
            models.Index(fields=['campaign_key']),
            models.Index(fields=['start_date_key']),
            models.Index(fields=['end_date_key']),
        ]

    def __str__(self):
        return f"CampaignPerf #{self.campaign_performance_key}"


class FactCustomerEmailList(models.Model):
    email_list_key = models.AutoField(primary_key=True)
    contact_key = models.IntegerField()
    list_name = models.CharField(max_length=100)
    subscribed_date_key = models.IntegerField()
    total_emails_sent = models.IntegerField(default=0)
    total_opens = models.IntegerField(default=0)
    total_clicks = models.IntegerField(default=0)
    dw_created_at = models.DateTimeField(null=True, blank=True)
    dw_updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = '[warehouse].[fact_customer_email_list]'
        managed = False
        indexes = [
            models.Index(fields=['contact_key']),
            models.Index(fields=['subscribed_date_key']),
            models.Index(fields=['list_name']),
        ]

    def __str__(self):
        return f"{self.list_name} (key={self.email_list_key})"


class FactCustomerMetrics(models.Model):
    customer_metrics_key = models.AutoField(primary_key=True)
    customer_key = models.IntegerField()
    segment = models.CharField(max_length=50)
    lifetime_value_usd = models.DecimalField(max_digits=14, decimal_places=2)
    purchase_frequency = models.IntegerField()
    days_since_last_purchase = models.IntegerField()
    avg_order_value_usd = models.DecimalField(max_digits=10, decimal_places=2)
    email_engagement_score = models.DecimalField(max_digits=5, decimal_places=2)
    churn_risk_score = models.DecimalField(max_digits=5, decimal_places=2)
    predicted_next_purchase_days = models.IntegerField()
    snapshot_date_key = models.IntegerField()
    dw_created_at = models.DateTimeField(null=True, blank=True)
    dw_updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = '[warehouse].[fact_customer_metrics]'
        managed = False
        indexes = [
            models.Index(fields=['customer_key']),
            models.Index(fields=['snapshot_date_key']),
            models.Index(fields=['segment']),
        ]

    def __str__(self):
        return f"CustomerMetrics #{self.customer_metrics_key}"
