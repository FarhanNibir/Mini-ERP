
from django import forms
from django.forms import inlineformset_factory

from apps.core.models import Company
from apps.parties.models import Supplier
from apps.inventory.models import Warehouse
from apps.catalog.models import Product

from .models import (
    PurchaseOrder,
    PurchaseOrderItem,
    PurchaseInvoice,
    PurchaseInvoiceItem,
)


# ==========================================================
# PURCHASE ORDER FORM
# ==========================================================

class PurchaseOrderForm(forms.ModelForm):

    class Meta:
        model = PurchaseOrder
        fields = [
            "company",
            "supplier",
            "warehouse",
            "order_date",
            "expected_date",
            "reference_no",
            "notes",
        ]

        widgets = {
            "company": forms.Select(attrs={"class": "form-select"}),
            "supplier": forms.Select(attrs={"class": "form-select"}),
            "warehouse": forms.Select(attrs={"class": "form-select"}),
            "order_date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
            "expected_date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
            "reference_no": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Reference number",
            }),
            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["company"].queryset = Company.objects.filter(
            is_active=True
        ).order_by("name")

        self.fields["supplier"].queryset = Supplier.objects.filter(
            is_active=True
        ).select_related("company").order_by("name")

        self.fields["warehouse"].queryset = Warehouse.objects.filter(
            is_active=True
        ).select_related("branch", "branch__company").order_by("name")

    def clean(self):
        cleaned_data = super().clean()

        company = cleaned_data.get("company")
        supplier = cleaned_data.get("supplier")
        warehouse = cleaned_data.get("warehouse")
        order_date = cleaned_data.get("order_date")
        expected_date = cleaned_data.get("expected_date")

        if company and supplier and supplier.company_id != company.id:
            self.add_error(
                "supplier",
                "Selected supplier does not belong to this company."
            )

        if company and warehouse and warehouse.branch.company_id != company.id:
            self.add_error(
                "warehouse",
                "Selected warehouse does not belong to this company."
            )

        if order_date and expected_date and expected_date < order_date:
            self.add_error(
                "expected_date",
                "Expected date cannot be before the order date."
            )

        return cleaned_data


# ==========================================================
# PURCHASE ORDER ITEM FORM
# ==========================================================

class PurchaseOrderItemForm(forms.ModelForm):

    class Meta:
        model = PurchaseOrderItem
        fields = [
            "product",
            "quantity",
            "unit_cost",
            "discount_percent",
        ]

        widgets = {
            "product": forms.Select(attrs={
                "class": "form-select product-select",
            }),
            "quantity": forms.NumberInput(attrs={
                "class": "form-control quantity-input",
                "step": "0.001",
                "min": "0.001",
            }),
            "unit_cost": forms.NumberInput(attrs={
                "class": "form-control cost-input",
                "step": "0.01",
                "min": "0",
            }),
            "discount_percent": forms.NumberInput(attrs={
                "class": "form-control discount-input",
                "step": "0.01",
                "min": "0",
                "max": "100",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["product"].queryset = Product.objects.filter(
            is_active=True
        ).order_by("name")


PurchaseOrderItemFormSet = inlineformset_factory(
    PurchaseOrder,
    PurchaseOrderItem,
    form=PurchaseOrderItemForm,
    extra=1,
    can_delete=True,
)


# ==========================================================
# PURCHASE INVOICE FORM
# ==========================================================

class PurchaseInvoiceForm(forms.ModelForm):

    class Meta:
        model = PurchaseInvoice
        fields = [
            "purchase_order",
            "company",
            "supplier",
            "warehouse",
            "invoice_no",
            "supplier_invoice_no",
            "invoice_date",
            "due_date",
            "reference_no",
            "notes",
        ]

        widgets = {
            "purchase_order": forms.Select(attrs={
                "class": "form-select",
                "id": "id_purchase_order",
            }),
            "company": forms.Select(attrs={"class": "form-select"}),
            "supplier": forms.Select(attrs={"class": "form-select"}),
            "warehouse": forms.Select(attrs={"class": "form-select"}),
            "invoice_no": forms.TextInput(attrs={
                "class": "form-control",
            }),
            "supplier_invoice_no": forms.TextInput(attrs={
                "class": "form-control",
            }),
            "invoice_date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
            "due_date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
            "reference_no": forms.TextInput(attrs={
                "class": "form-control",
            }),
            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["company"].queryset = Company.objects.filter(
            is_active=True
        ).order_by("name")

        # Detect the selected Purchase Order.
        purchase_order_id = (
            self.data.get("purchase_order")
            or self.initial.get("purchase_order")
            or self.instance.purchase_order_id
        )

        selected_order = None

        if purchase_order_id:
            selected_order = (
                PurchaseOrder.objects
                .select_related("company", "supplier", "warehouse")
                .filter(pk=purchase_order_id)
                .exclude(status=PurchaseOrder.Status.CANCELLED)
                .first()
            )

        # When an order is selected, its company and supplier
        # determine the available related dropdown options.
        if selected_order:
            company_id = selected_order.company_id
            supplier_id = selected_order.supplier_id
        else:
            company_id = (
                self.data.get("company")
                or self.initial.get("company")
                or self.instance.company_id
            )

            supplier_id = (
                self.data.get("supplier")
                or self.initial.get("supplier")
                or self.instance.supplier_id
            )

        supplier_queryset = Supplier.objects.filter(
            is_active=True
        ).order_by("name")

        warehouse_queryset = Warehouse.objects.filter(
            is_active=True
        ).select_related("branch").order_by("name")

        purchase_order_queryset = (
            PurchaseOrder.objects
            .exclude(status=PurchaseOrder.Status.CANCELLED)
            .select_related("company", "supplier", "warehouse")
            .order_by("-order_date", "-id")
        )

        if company_id:
            supplier_queryset = supplier_queryset.filter(
                company_id=company_id
            )

            warehouse_queryset = warehouse_queryset.filter(
                branch__company_id=company_id
            )

            purchase_order_queryset = purchase_order_queryset.filter(
                company_id=company_id
            )

        if supplier_id:
            purchase_order_queryset = purchase_order_queryset.filter(
                supplier_id=supplier_id
            )

        self.fields["supplier"].queryset = supplier_queryset
        self.fields["warehouse"].queryset = warehouse_queryset
        self.fields["purchase_order"].queryset = purchase_order_queryset

    def clean(self):
        cleaned_data = super().clean()

        company = cleaned_data.get("company")
        supplier = cleaned_data.get("supplier")
        warehouse = cleaned_data.get("warehouse")
        purchase_order = cleaned_data.get("purchase_order")

        if purchase_order:
            # Purchase Order is the source of truth.
            cleaned_data["company"] = purchase_order.company
            cleaned_data["supplier"] = purchase_order.supplier
            cleaned_data["warehouse"] = purchase_order.warehouse

        else:
            if company and supplier:
                if supplier.company_id != company.id:
                    self.add_error(
                        "supplier",
                        "Selected supplier does not belong to this company."
                    )

            if company and warehouse:
                if warehouse.branch.company_id != company.id:
                    self.add_error(
                        "warehouse",
                        "Selected warehouse does not belong to this company."
                    )

        return cleaned_data


# ==========================================================
# PURCHASE INVOICE ITEM FORM
# ==========================================================

class PurchaseInvoiceItemForm(forms.ModelForm):

    class Meta:
        model = PurchaseInvoiceItem
        fields = [
            "product",
            "quantity",
            "unit_cost",
            "discount_percent",
            "tax_percent",
        ]

        widgets = {
            "product": forms.Select(attrs={
                "class": "form-select product-select",
            }),
            "quantity": forms.NumberInput(attrs={
                "class": "form-control quantity-input",
                "step": "0.001",
                "min": "0.001",
            }),
            "unit_cost": forms.NumberInput(attrs={
                "class": "form-control unit-cost-input",
                "step": "0.01",
                "min": "0",
            }),
            "discount_percent": forms.NumberInput(attrs={
                "class": "form-control discount-input",
                "step": "0.01",
                "min": "0",
                "max": "100",
            }),
            "tax_percent": forms.NumberInput(attrs={
                "class": "form-control tax-input",
                "step": "0.01",
                "min": "0",
                "max": "100",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["product"].queryset = Product.objects.filter(
            is_active=True
        ).order_by("name")


PurchaseInvoiceItemFormSet = inlineformset_factory(
    PurchaseInvoice,
    PurchaseInvoiceItem,
    form=PurchaseInvoiceItemForm,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True,
)
