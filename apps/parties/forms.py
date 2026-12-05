
from django import forms

from apps.core.models import Company
from .models import Supplier


class SupplierForm(forms.ModelForm):

    class Meta:
        model = Supplier
        fields = [
            "company",
            "code",
            "name",
            "contact_person",
            "email",
            "phone",
            "alternate_phone",
            "tax_number",
            "address",
            "city",
            "country",
            "opening_balance",
            "notes",
            "is_active",
        ]

        widgets = {
            "company": forms.Select(attrs={
                "class": "form-select",
            }),
            "code": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. SUP-001",
            }),
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Supplier name",
            }),
            "contact_person": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Contact person",
            }),
            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "supplier@example.com",
            }),
            "phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Phone number",
            }),
            "alternate_phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Alternate phone number",
            }),
            "tax_number": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Tax / BIN number",
            }),
            "address": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Supplier address",
            }),
            "city": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "City",
            }),
            "country": forms.TextInput(attrs={
                "class": "form-control",
            }),
            "opening_balance": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01",
                "min": "0",
            }),
            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Additional notes",
            }),
            "is_active": forms.CheckboxInput(attrs={
                "class": "form-check-input",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["company"].queryset = Company.objects.filter(
            is_active=True
        ).order_by("name")

        self.fields["opening_balance"].help_text = (
            "Enter the opening payable balance for this supplier."
        )

    def clean_code(self):
        return self.cleaned_data["code"].strip().upper()

    def clean_name(self):
        return self.cleaned_data["name"].strip()



from django import forms

from apps.core.models import Company
from .models import Supplier, Customer


class SupplierForm(forms.ModelForm):

    class Meta:
        model = Supplier
        fields = [
            "company",
            "code",
            "name",
            "contact_person",
            "email",
            "phone",
            "alternate_phone",
            "tax_number",
            "address",
            "city",
            "country",
            "opening_balance",
            "notes",
            "is_active",
        ]

        widgets = {
            "company": forms.Select(attrs={"class": "form-select"}),
            "code": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. SUP-001",
            }),
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Supplier name",
            }),
            "contact_person": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Contact person",
            }),
            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "supplier@example.com",
            }),
            "phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Phone number",
            }),
            "alternate_phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Alternate phone number",
            }),
            "tax_number": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Tax / BIN number",
            }),
            "address": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Supplier address",
            }),
            "city": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "City",
            }),
            "country": forms.TextInput(attrs={"class": "form-control"}),
            "opening_balance": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01",
                "min": "0",
            }),
            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Additional notes",
            }),
            "is_active": forms.CheckboxInput(attrs={
                "class": "form-check-input",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["company"].queryset = Company.objects.filter(
            is_active=True
        ).order_by("name")

        self.fields["opening_balance"].help_text = (
            "Enter the opening payable balance for this supplier."
        )

    def clean_code(self):
        return self.cleaned_data["code"].strip().upper()

    def clean_name(self):
        return self.cleaned_data["name"].strip()


class CustomerForm(forms.ModelForm):

    class Meta:
        model = Customer
        fields = [
            "company",
            "code",
            "name",
            "contact_person",
            "email",
            "phone",
            "alternate_phone",
            "tax_number",
            "address",
            "city",
            "country",
            "opening_balance",
            "notes",
            "is_active",
        ]

        widgets = {
            "company": forms.Select(attrs={"class": "form-select"}),
            "code": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. CUS-001",
            }),
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Customer name",
            }),
            "contact_person": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Contact person",
            }),
            "email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "customer@example.com",
            }),
            "phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Phone number",
            }),
            "alternate_phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Alternate phone number",
            }),
            "tax_number": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Tax / BIN number",
            }),
            "address": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Customer address",
            }),
            "city": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "City",
            }),
            "country": forms.TextInput(attrs={"class": "form-control"}),
            "opening_balance": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01",
                "min": "0",
            }),
            "notes": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Additional notes",
            }),
            "is_active": forms.CheckboxInput(attrs={
                "class": "form-check-input",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["company"].queryset = Company.objects.filter(
            is_active=True
        ).order_by("name")

        self.fields["opening_balance"].help_text = (
            "Enter the opening receivable balance for this customer."
        )

    def clean_code(self):
        return self.cleaned_data["code"].strip().upper()

    def clean_name(self):
        return self.cleaned_data["name"].strip()
