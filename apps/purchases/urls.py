from django.urls import path
from . import views

app_name = "purchases"

urlpatterns = [
    path("orders/", views.purchase_order_list, name="purchase_order_list"),
    path("orders/create/", views.purchase_order_create, name="purchase_order_create"),
    path("orders/<int:pk>/", views.purchase_order_detail, name="purchase_order_detail"),
    path("orders/<int:pk>/edit/", views.purchase_order_edit, name="purchase_order_edit"),
    path("orders/<int:pk>/status/", views.purchase_order_update_status, name="purchase_order_update_status"),
    path("orders/<int:pk>/delete/", views.purchase_order_delete, name="purchase_order_delete"),
    path("orders/product-options/", views.purchase_order_product_options, name="purchase_order_product_options"),
    # Purchase Invoices
path("invoices/", views.purchase_invoice_list, name="purchase_invoice_list"),
path("invoices/create/", views.purchase_invoice_create, name="purchase_invoice_create"),
path("invoices/<int:pk>/", views.purchase_invoice_detail, name="purchase_invoice_detail"),
path("invoices/<int:pk>/edit/", views.purchase_invoice_edit, name="purchase_invoice_edit"),
path("invoices/<int:pk>/post/", views.purchase_invoice_post, name="purchase_invoice_post"),
path("invoices/<int:pk>/cancel/", views.purchase_invoice_cancel, name="purchase_invoice_cancel"),
path("invoices/<int:pk>/delete/", views.purchase_invoice_delete, name="purchase_invoice_delete"),
path("invoices/product-options/", views.purchase_invoice_product_options, name="purchase_invoice_product_options"),
]