
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

from apps.core.models import Company
from apps.parties.models import Customer
from apps.inventory.models import Warehouse
from apps.catalog.models import Product


class SalesOrder(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        CONFIRMED = "CONFIRMED", "Confirmed"
        PARTIAL = "PARTIAL", "Partially Invoiced"
        INVOICED = "INVOICED", "Invoiced"
        CANCELLED = "CANCELLED", "Cancelled"

    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="sales_orders",
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="sales_orders",
    )

    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="sales_orders",
    )

    order_no = models.CharField(max_length=50)

    order_date = models.DateField()
    expected_delivery_date = models.DateField(
        null=True,
        blank=True,
    )

    reference_no = models.CharField(
        max_length=100,
        blank=True,
    )

    notes = models.TextField(blank=True)

    subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )

    discount_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )

    tax_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )

    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-order_date", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "order_no"],
                name="unique_sales_order_no_per_company",
            ),
        ]

    def __str__(self):
        return self.order_no

    def clean(self):
        super().clean()

        if self.order_no:
            self.order_no = self.order_no.strip().upper()

        if self.customer_id and self.company_id:
            if self.customer.company_id != self.company_id:
                from django.core.exceptions import ValidationError
                raise ValidationError({
                    "customer": "Customer must belong to the selected company."
                })


class SalesOrderItem(models.Model):

    sales_order = models.ForeignKey(
        SalesOrder,
        on_delete=models.CASCADE,
        related_name="items",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="sales_order_items",
    )

    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        validators=[MinValueValidator(0.001)],
    )

    unit_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ],
    )

    @property
    def gross_amount(self):
        return self.quantity * self.unit_price

    @property
    def discount_amount(self):
        return self.gross_amount * self.discount_percent / 100

    @property
    def line_total(self):
        return self.gross_amount - self.discount_amount

    def __str__(self):
        return f"{self.sales_order.order_no} - {self.product.name}"

class SalesInvoice(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        CANCELLED = "CANCELLED", "Cancelled"

    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="sales_invoices"
    )

    sales_order = models.ForeignKey(
        SalesOrder,
        on_delete=models.PROTECT,
        related_name="invoices",
        null=True,
        blank=True
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name="sales_invoices"
    )

    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="sales_invoices"
    )

    invoice_no = models.CharField(max_length=50)
    invoice_date = models.DateField()
    due_date = models.DateField(null=True, blank=True)

    reference_no = models.CharField(
        max_length=100,
        blank=True
    )

    subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0
    )

    discount_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0
    )

    tax_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0
    )

    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-invoice_date", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "invoice_no"],
                name="unique_sales_invoice_company_number"
            )
        ]

    def __str__(self):
        return self.invoice_no

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.invoice_no:
            self.invoice_no = self.invoice_no.strip().upper()

        if self.customer_id and self.company_id:
            if self.customer.company_id != self.company_id:
                raise ValidationError({
                    "customer": "The customer does not belong to this company."
                })

        if self.sales_order_id:
            if self.sales_order.company_id != self.company_id:
                raise ValidationError({
                    "sales_order": "The Sales Order belongs to another company."
                })

            if self.sales_order.customer_id != self.customer_id:
                raise ValidationError({
                    "customer": "The customer must match the selected Sales Order."
                })


class SalesInvoiceItem(models.Model):

    sales_invoice = models.ForeignKey(
        SalesInvoice,
        on_delete=models.CASCADE,
        related_name="items"
    )

    sales_order_item = models.ForeignKey(
        SalesOrderItem,
        on_delete=models.PROTECT,
        related_name="invoice_items",
        null=True,
        blank=True
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="sales_invoice_items"
    )

    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        validators=[MinValueValidator(0.001)]
    )

    unit_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100)
        ]
    )

    @property
    def gross_amount(self):
        return self.quantity * self.unit_price

    @property
    def discount_amount(self):
        return self.gross_amount * self.discount_percent / 100

    @property
    def line_total(self):
        return self.gross_amount - self.discount_amount

    def __str__(self):
        return f"{self.product.name} - {self.quantity}"

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.sales_invoice_id and self.product_id:
            if self.product.company_id != self.sales_invoice.company_id:
                raise ValidationError({
                    "product": "The product does not belong to this company."
                })

        if self.sales_order_item_id and self.sales_invoice_id:
            order_item = self.sales_order_item

            if order_item.sales_order_id != self.sales_invoice.sales_order_id:
                raise ValidationError({
                    "sales_order_item": "This item does not belong to the selected Sales Order."
                })

            if order_item.product_id != self.product_id:
                raise ValidationError({
                    "product": "The product does not match the Sales Order item."
                })
