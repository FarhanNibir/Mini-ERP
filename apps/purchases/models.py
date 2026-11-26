
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError

from apps.core.models import Company
from apps.catalog.models import Product
from apps.parties.models import Supplier
from apps.inventory.models import Warehouse


# =====================================================
# PURCHASE ORDER
# =====================================================

class PurchaseOrder(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SENT = "SENT", "Sent"
        PARTIAL = "PARTIAL", "Partially Received"
        RECEIVED = "RECEIVED", "Received"
        CANCELLED = "CANCELLED", "Cancelled"

    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="purchase_orders",
    )

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="purchase_orders",
    )

    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="purchase_orders",
    )

    order_no = models.CharField(max_length=50)
    order_date = models.DateField()
    expected_date = models.DateField(null=True, blank=True)

    reference_no = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    subtotal = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )

    discount_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )

    tax_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )

    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-order_date", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "order_no"],
                name="unique_purchase_order_no_per_company",
            ),
        ]

    def __str__(self):
        return self.order_no

    def clean(self):
        super().clean()

        if self.supplier_id and self.company_id:
            if self.supplier.company_id != self.company_id:
                raise ValidationError({
                    "supplier": "Supplier must belong to the selected company."
                })

        if self.warehouse_id and self.company_id:
            if self.warehouse.branch.company_id != self.company_id:
                raise ValidationError({
                    "warehouse": "Warehouse must belong to the selected company."
                })


class PurchaseOrderItem(models.Model):

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name="items",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="purchase_order_items",
    )

    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        validators=[MinValueValidator(0.001)],
    )

    unit_cost = models.DecimalField(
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

    received_quantity = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        default=0,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["purchase_order", "product"],
                name="unique_product_per_purchase_order",
            ),
        ]

    def __str__(self):
        return f"{self.product.name} - {self.quantity}"

    @property
    def gross_amount(self):
        return self.quantity * self.unit_cost

    @property
    def discount_amount(self):
        return self.gross_amount * self.discount_percent / 100

    @property
    def line_total(self):
        return self.gross_amount - self.discount_amount

    def clean(self):
        super().clean()

        if self.purchase_order_id and self.product_id:
            if self.product.company_id != self.purchase_order.company_id:
                raise ValidationError({
                    "product": "Product must belong to the purchase order company."
                })

        if self.received_quantity > self.quantity:
            raise ValidationError({
                "received_quantity": "Received quantity cannot exceed ordered quantity."
            })


# =====================================================
# PURCHASE INVOICE
# =====================================================

class PurchaseInvoice(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        CANCELLED = "CANCELLED", "Cancelled"

    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="purchase_invoices",
    )

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name="purchase_invoices",
    )

    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.PROTECT,
        related_name="purchase_invoices",
    )

    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.PROTECT,
        related_name="invoices",
        null=True,
        blank=True,
    )

    invoice_no = models.CharField(max_length=50)
    supplier_invoice_no = models.CharField(max_length=100, blank=True)

    invoice_date = models.DateField()
    due_date = models.DateField(null=True, blank=True)

    reference_no = models.CharField(max_length=100, blank=True)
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
    )

    tax_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )

    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
    )

    paid_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-invoice_date", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "invoice_no"],
                name="unique_purchase_invoice_no_per_company",
            ),
        ]

    def __str__(self):
        return self.invoice_no

    def clean(self):
        super().clean()

        if self.supplier_id and self.company_id:
            if self.supplier.company_id != self.company_id:
                raise ValidationError({
                    "supplier": "Supplier must belong to the selected company."
                })

        if self.warehouse_id and self.company_id:
            if self.warehouse.branch.company_id != self.company_id:
                raise ValidationError({
                    "warehouse": "Warehouse must belong to the selected company."
                })

        if self.purchase_order_id:
            if self.purchase_order.company_id != self.company_id:
                raise ValidationError({
                    "purchase_order": "Purchase order belongs to another company."
                })

            if self.purchase_order.supplier_id != self.supplier_id:
                raise ValidationError({
                    "purchase_order": "Purchase order supplier does not match."
                })

        if self.paid_amount > self.total_amount:
            raise ValidationError({
                "paid_amount": "Paid amount cannot exceed invoice total."
            })

    @property
    def due_amount(self):
        return self.total_amount - self.paid_amount

    @property
    def payment_status(self):
        if self.paid_amount <= 0:
            return "Unpaid"
        if self.paid_amount >= self.total_amount:
            return "Paid"
        return "Partially Paid"


class PurchaseInvoiceItem(models.Model):

    purchase_invoice = models.ForeignKey(
        PurchaseInvoice,
        on_delete=models.CASCADE,
        related_name="items",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="purchase_invoice_items",
    )

    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        validators=[MinValueValidator(0.001)],
    )

    unit_cost = models.DecimalField(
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

    tax_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ],
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.product.name} - {self.quantity}"

    @property
    def gross_amount(self):
        return self.quantity * self.unit_cost

    @property
    def discount_amount(self):
        return self.gross_amount * self.discount_percent / 100

    @property
    def taxable_amount(self):
        return self.gross_amount - self.discount_amount

    @property
    def tax_amount(self):
        return self.taxable_amount * self.tax_percent / 100

    @property
    def line_total(self):
        return self.taxable_amount + self.tax_amount

    def clean(self):
        super().clean()

        if self.purchase_invoice_id and self.product_id:
            if self.product.company_id != self.purchase_invoice.company_id:
                raise ValidationError({
                    "product": "Product must belong to the invoice company."
                })


# =====================================================
# PURCHASE RETURN
# =====================================================

class PurchaseReturn(models.Model):

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        POSTED = "POSTED", "Posted"
        CANCELLED = "CANCELLED", "Cancelled"

    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="purchase_returns",
    )

    purchase_invoice = models.ForeignKey(
        PurchaseInvoice,
        on_delete=models.PROTECT,
        related_name="returns",
    )

    return_no = models.CharField(max_length=50)
    return_date = models.DateField()

    reason = models.TextField(blank=True)
    notes = models.TextField(blank=True)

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
        ordering = ["-return_date", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["company", "return_no"],
                name="unique_purchase_return_no_per_company",
            ),
        ]

    def __str__(self):
        return self.return_no

    def clean(self):
        super().clean()

        if self.purchase_invoice_id:
            if self.purchase_invoice.company_id != self.company_id:
                raise ValidationError({
                    "purchase_invoice": "Invoice belongs to another company."
                })

            if self.purchase_invoice.status != PurchaseInvoice.Status.POSTED:
                raise ValidationError({
                    "purchase_invoice": "Only posted invoices can be returned."
                })


class PurchaseReturnItem(models.Model):

    purchase_return = models.ForeignKey(
        PurchaseReturn,
        on_delete=models.CASCADE,
        related_name="items",
    )

    invoice_item = models.ForeignKey(
        PurchaseInvoiceItem,
        on_delete=models.PROTECT,
        related_name="return_items",
    )

    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=3,
        validators=[MinValueValidator(0.001)],
    )

    unit_cost = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.invoice_item.product.name} - {self.quantity}"

    @property
    def line_total(self):
        return self.quantity * self.unit_cost

    def clean(self):
        super().clean()

        if self.purchase_return_id and self.invoice_item_id:
            if (
                self.invoice_item.purchase_invoice_id
                != self.purchase_return.purchase_invoice_id
            ):
                raise ValidationError({
                    "invoice_item": "This item does not belong to the selected invoice."
                })
