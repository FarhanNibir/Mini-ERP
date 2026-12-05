
from django.urls import path
from . import views

app_name = "sales"

urlpatterns = [
    path(
        "orders/",
        views.sales_order_list,
        name="sales_order_list",
    ),
    path(
        "orders/create/",
        views.sales_order_create,
        name="sales_order_create",
    ),
    path(
        "orders/<int:pk>/",
        views.sales_order_detail,
        name="sales_order_detail",
    ),
    path(
        "orders/<int:pk>/edit/",
        views.sales_order_edit,
        name="sales_order_edit",
    ),
    path(
        "orders/<int:pk>/confirm/",
        views.sales_order_confirm,
        name="sales_order_confirm",
    ),
    path(
        "orders/<int:pk>/delete/",
        views.sales_order_delete,
        name="sales_order_delete",
    ),
    path(
        "products/<int:product_id>/selling-price/",
        views.product_selling_price,
        name="product_selling_price"
    ),
        # Sales Invoice URLs
    path(
        "invoices/",
        views.sales_invoice_list,
        name="sales_invoice_list"
    ),

    path(
        "invoices/create/",
        views.sales_invoice_create,
        name="sales_invoice_create"
    ),

    path(
        "invoices/<int:pk>/",
        views.sales_invoice_detail,
        name="sales_invoice_detail"
    ),

    path(
        "invoices/<int:pk>/edit/",
        views.sales_invoice_edit,
        name="sales_invoice_edit"
    ),
    path(
        "orders/<int:pk>/invoice-data/",
        views.sales_order_invoice_data,
        name="sales_order_invoice_data",
    ),
]
