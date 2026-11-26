
from django import forms
from django.forms import inlineformset_factory

from apps.core.models import Company
from apps.parties.models import Supplier
from apps.inventory.models import Warehouse
from apps.catalog.models import Product

from .models import PurchaseOrder, PurchaseOrderItem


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

    # Display all active suppliers.
    self.fields["supplier"].queryset = Supplier.objects.filter(
        is_active=True
    ).select_related("company").order_by("name")

    # Display all active warehouses.
    self.fields["warehouse"].queryset = Warehouse.objects.filter(
        is_active=True
    ).select_related("branch").order_by("name")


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

def clean(self):
        cleaned_data = super().clean()

        company = cleaned_data.get("company")
        supplier = cleaned_data.get("supplier")
        warehouse = cleaned_data.get("warehouse")
        order_date = cleaned_data.get("order_date")
        expected_date = cleaned_data.get("expected_date")

        if company and supplier and supplier.company_id != company.id:
            self.add_error("supplier", "Select a supplier belonging to this company.")

        if company and warehouse and warehouse.branch.company_id != company.id:
            self.add_error("warehouse", "Select a warehouse belonging to this company.")

        if order_date and expected_date and expected_date < order_date:
            self.add_error("expected_date", "Expected date cannot be before the order date.")

        return cleaned_data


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

    # Display all active products.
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
