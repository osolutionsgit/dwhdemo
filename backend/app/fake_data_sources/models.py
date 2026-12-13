from django.db import models

class Customer(models.Model):
    """Customer operational data (source for warehouse)."""

    customer_id = models.AutoField(primary_key=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    country = models.CharField(max_length=2, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'customers'
        managed = False  # Managed by data_sources
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.email})"


class Product(models.Model):
    """Product operational data (source for warehouse)."""

    product_id = models.AutoField(primary_key=True)
    product_name = models.CharField(max_length=255, unique=True)
    category = models.CharField(max_length=100, blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock_quantity = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'products'
        managed = False  # Managed by data_sources
        indexes = [
            models.Index(fields=['category']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"{self.product_name} (${self.price})"


class Order(models.Model):
    """Order operational data (source for warehouse)."""

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    order_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='orders')
    order_date = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orders'
        managed = False  # Managed by data_sources
        indexes = [
            models.Index(fields=['customer_id']),
            models.Index(fields=['order_date']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"Order #{self.order_id} ({self.status})"

    # def recalculate_total(self):
    #     """Recalculate total_amount from order items."""
    #     total = sum(
    #         item.quantity * item.unit_price 
    #         for item in self.order_items.all()
    #     )
    #     self.total_amount = total
    #     self.save()


class OrderItem(models.Model):
    """Order line items operational data (source for warehouse)."""

    order_item_id = models.AutoField(primary_key=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='order_items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'order_items'
        managed = False  # Managed by data_sources
        indexes = [
            models.Index(fields=['order_id']),
            models.Index(fields=['product_id']),
        ]
        constraints = [
            models.UniqueConstraint(fields=['order_id', 'product_id'], name='uq_order_product'),
        ]

    def __str__(self):
        return f"OrderItem #{self.order_item_id}: {self.product.product_name} x{self.quantity}"

    @property
    def line_total(self):
        return self.quantity * self.unit_price
