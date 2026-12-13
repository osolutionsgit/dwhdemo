from django.contrib import admin

from utils.admin import UnmanagedModelAdmin
from .models import Customer, Product, Order, OrderItem


@admin.register(Customer)
class CustomerAdmin(UnmanagedModelAdmin):
    pass

@admin.register(Product)
class ProductAdmin(UnmanagedModelAdmin):
    pass

@admin.register(Order)
class OrderAdmin(UnmanagedModelAdmin):
    pass

