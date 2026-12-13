from django.contrib import admin

from utils.admin import UnmanagedModelAdmin
from .models import (
    DimensionCustomer, FactOrder, DimensionDate, DimensionProduct, DWLoadLog,
    DimensionCampaign, DimensionContact, FactCampaignPerformance, FactCustomerEmailList, 
    FactCustomerMetrics
)



@admin.register(FactOrder)
class FactOrderAdmin(UnmanagedModelAdmin):
    pass

@admin.register(DimensionDate)
class DimensionDateAdmin(UnmanagedModelAdmin):
    pass

@admin.register(DimensionProduct)
class DimensionProductAdmin(UnmanagedModelAdmin):
    pass

@admin.register(DWLoadLog)
class DWLoadLogAdmin(UnmanagedModelAdmin):
    pass

@admin.register(DimensionCustomer)
class DimensionCustomerAdmin(UnmanagedModelAdmin):
    list_display = (
        "customer_key",
        "customer_id",
        "first_name",
        "last_name",
        "email",
        "phone",
        "country",
        "dw_created_at",
        "dw_updated_at",
    )
    search_fields = ("customer_id", "first_name", "last_name", "email")
    list_filter = ("country",)
    ordering = ("customer_key",)

@admin.register(DimensionCampaign)
class DimensionCampaignAdmin(UnmanagedModelAdmin):
    pass

@admin.register(DimensionContact)
class DimensionContactAdmin(UnmanagedModelAdmin):
    pass

@admin.register(FactCampaignPerformance)
class FactCampaignPerformanceAdmin(UnmanagedModelAdmin):
    pass

@admin.register(FactCustomerEmailList)
class FactCustomerEmailListAdmin(UnmanagedModelAdmin):
    pass

@admin.register(FactCustomerMetrics)
class FactCustomerMetricsAdmin(UnmanagedModelAdmin):
    pass
