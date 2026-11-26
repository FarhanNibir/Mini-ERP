from django.contrib import admin

from .models import (
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseInvoice,
    PurchaseInvoiceItem,
    PurchaseReturn,
    PurchaseReturnItem,
)


class PurchaseOrderItemInline(admin.TabularInline):
    model = PurchaseOrderItem
    extra = 0


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_no",
        "company",
        "supplier",
        "order_date",
        "total_amount",
        "status",
    )
    list_filter = ("company", "status", "order_date")
    search_fields = ("order_no", "supplier__name")
    inlines = [PurchaseOrderItemInline]


class PurchaseInvoiceItemInline(admin.TabularInline):
    model = PurchaseInvoiceItem
    extra = 0


@admin.register(PurchaseInvoice)
class PurchaseInvoiceAdmin(admin.ModelAdmin):
    list_display = (
        "invoice_no",
        "company",
        "supplier",
        "invoice_date",
        "total_amount",
        "paid_amount",
        "status",
    )
    list_filter = ("company", "status", "invoice_date")
    search_fields = ("invoice_no", "supplier_invoice_no", "supplier__name")
    inlines = [PurchaseInvoiceItemInline]


class PurchaseReturnItemInline(admin.TabularInline):
    model = PurchaseReturnItem
    extra = 0


@admin.register(PurchaseReturn)
class PurchaseReturnAdmin(admin.ModelAdmin):
    list_display = (
        "return_no",
        "company",
        "purchase_invoice",
        "return_date",
        "total_amount",
        "status",
    )
    list_filter = ("company", "status", "return_date")
    search_fields = ("return_no", "purchase_invoice__invoice_no")
    inlines = [PurchaseReturnItemInline]