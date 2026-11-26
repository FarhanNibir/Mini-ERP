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
]