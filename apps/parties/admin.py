from django.contrib import admin
from .models import Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "company",
        "phone",
        "email",
        "is_active",
    )
    list_filter = ("company", "is_active")
    search_fields = ("code", "name", "phone", "email")
    list_per_page = 25