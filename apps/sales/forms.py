
from django import forms
from django.forms import inlineformset_factory

from apps.core.models import Company
from apps.parties.models import Customer
from apps.inventory.models import Warehouse
from apps.catalog.models import Product

from .models import SalesOrder, SalesOrderItem, SalesInvoice, SalesInvoiceItem

class SalesOrderForm(forms.ModelForm):

    class Meta:
        model = SalesOrder
        fields = [
            "company",
            "customer",
            "warehouse",
            "order_no",
            "order_date",
            "expected_delivery_date",
            "reference_no",
            "notes",
        ]

        widgets = {
            "company": forms.Select(attrs={
                "class": "form-select",
            }),
            "customer": forms.Select(attrs={
                "class": "form-select",
            }),
            "warehouse": forms.Select(attrs={
                "class": "form-select",
            }),
            "order_no": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Auto generated",
                "readonly": True,
            }),
            "order_date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
            "expected_delivery_date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
            "reference_no": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Customer reference number",
            }),
            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Additional notes",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["company"].queryset = Company.objects.filter(
            is_active=True
        ).order_by("name")

        self.fields["customer"].queryset = Customer.objects.filter(
            is_active=True
        ).order_by("name")

        self.fields["warehouse"].queryset = Warehouse.objects.all().order_by(
            "name"
        )

        self.fields["expected_delivery_date"].required = False
        self.fields["reference_no"].required = False
        self.fields["notes"].required = False

        if self.instance.pk:
            self.fields["order_no"].required = True
        else:
            self.fields["order_no"].required = False

    def clean(self):
        cleaned_data = super().clean()

        company = cleaned_data.get("company")
        customer = cleaned_data.get("customer")

        if company and customer:
            if customer.company_id != company.id:
                self.add_error(
                    "customer",
                    "The selected customer does not belong to this company."
                )

        return cleaned_data

class SalesOrderItemForm(forms.ModelForm):

    class Meta:
        model = SalesOrderItem
        fields = [
            "product",
            "quantity",
            "unit_price",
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
            "unit_price": forms.NumberInput(attrs={
                "class": "form-control unit-price-input",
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


SalesOrderItemFormSet = inlineformset_factory(
    SalesOrder,
    SalesOrderItem,
    form=SalesOrderItemForm,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True,
)

class SalesInvoiceForm(forms.ModelForm):

    class Meta:
        model = SalesInvoice

        fields = [
            "company",
            "sales_order",
            "customer",
            "warehouse",
            "invoice_no",
            "invoice_date",
            "due_date",
            "reference_no",
            "notes",
        ]

        widgets = {
            "company": forms.Select(
                attrs={"class": "form-select"}
            ),
            "sales_order": forms.Select(
                attrs={"class": "form-select"}
            ),
            "customer": forms.Select(
                attrs={"class": "form-select"}
            ),
            "warehouse": forms.Select(
                attrs={"class": "form-select"}
            ),
            "invoice_no": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Auto generated",
                    "readonly": "readonly",
                }
            ),
            "invoice_date": forms.DateInput(
                attrs={
                    "class": "form-control",
                    "type": "date",
                }
            ),
            "due_date": forms.DateInput(
                attrs={
                    "class": "form-control",
                    "type": "date",
                }
            ),
            "reference_no": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Reference number",
                }
            ),
            "notes": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Invoice notes",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["invoice_no"].required = False
        self.fields["company"].queryset = Company.objects.filter(
            is_active=True
        )

        self.fields["customer"].queryset = Customer.objects.filter(
            is_active=True
        )

        self.fields["warehouse"].queryset = Warehouse.objects.all()

        self.fields["sales_order"].queryset = SalesOrder.objects.filter(
            status__in=[
                SalesOrder.Status.CONFIRMED,
                SalesOrder.Status.PARTIAL,
            ]
        )

        self.fields["sales_order"].required = False
        self.fields["due_date"].required = False

    def clean(self):
        cleaned_data = super().clean()

        company = cleaned_data.get("company")
        customer = cleaned_data.get("customer")
        sales_order = cleaned_data.get("sales_order")

        if company and customer:
            if customer.company_id != company.id:
                self.add_error(
                    "customer",
                    "The selected customer does not belong to this company."
                )

        if sales_order and company:
            if sales_order.company_id != company.id:
                self.add_error(
                    "sales_order",
                    "The selected Sales Order belongs to another company."
                )

            if customer and sales_order.customer_id != customer.id:
                self.add_error(
                    "customer",
                    "The customer must match the selected Sales Order."
                )

        return cleaned_data

class SalesInvoiceItemForm(forms.ModelForm):

    class Meta:
        model = SalesInvoiceItem
        fields = [
            "sales_order_item",
            "product",
            "quantity",
            "unit_price",
            "discount_percent",
        ]

        widgets = {
            "sales_order_item": forms.HiddenInput(),
            "product": forms.Select(attrs={
                "class": "form-select product-select",
            }),
            "quantity": forms.NumberInput(attrs={
                "class": "form-control quantity-input",
                "step": "0.001",
                "min": "0.001",
            }),
            "unit_price": forms.NumberInput(attrs={
                "class": "form-control unit-price-input",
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

        self.fields["sales_order_item"].queryset = (
            SalesOrderItem.objects.select_related("sales_order")
        )

        self.fields["product"].queryset = Product.objects.filter(
            is_active=True
        )

SalesInvoiceItemFormSet = inlineformset_factory(
    SalesInvoice,
    SalesInvoiceItem,
    form=SalesInvoiceItemForm,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True,
)
