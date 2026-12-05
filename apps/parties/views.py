
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.views.decorators.http import require_POST

from .models import Supplier, Customer
from .forms import SupplierForm, CustomerForm


# =========================
# SUPPLIER VIEWS
# =========================

def supplier_list(request):
    search_query = request.GET.get("search", "").strip()
    company_id = request.GET.get("company", "")
    status = request.GET.get("status", "")

    suppliers = Supplier.objects.select_related(
        "company"
    ).order_by("company__name", "name")

    if search_query:
        suppliers = suppliers.filter(
            Q(code__icontains=search_query) |
            Q(name__icontains=search_query) |
            Q(contact_person__icontains=search_query) |
            Q(phone__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    if company_id:
        suppliers = suppliers.filter(company_id=company_id)

    if status == "active":
        suppliers = suppliers.filter(is_active=True)
    elif status == "inactive":
        suppliers = suppliers.filter(is_active=False)

    context = {
        "suppliers": suppliers,
        "search_query": search_query,
        "selected_company": company_id,
        "selected_status": status,
        "companies": Supplier._meta.get_field(
            "company"
        ).related_model.objects.filter(
            is_active=True
        ).order_by("name"),
        "total_suppliers": suppliers.count(),
    }

    return render(request, "parties/supplier_list.html", context)


def supplier_create(request):
    if request.method == "POST":
        form = SupplierForm(request.POST)

        if form.is_valid():
            supplier = form.save()

            messages.success(
                request,
                f"Supplier '{supplier.name}' created successfully."
            )

            return redirect("parties:supplier_list")
    else:
        form = SupplierForm()

    return render(request, "parties/supplier_form.html", {
        "form": form,
        "page_title": "Add Supplier",
        "submit_label": "Save Supplier",
    })


def supplier_edit(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)

    if request.method == "POST":
        form = SupplierForm(request.POST, instance=supplier)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                f"Supplier '{supplier.name}' updated successfully."
            )

            return redirect("parties:supplier_list")
    else:
        form = SupplierForm(instance=supplier)

    return render(request, "parties/supplier_form.html", {
        "form": form,
        "page_title": "Edit Supplier",
        "submit_label": "Update Supplier",
        "supplier": supplier,
    })


def supplier_detail(request, pk):
    supplier = get_object_or_404(
        Supplier.objects.select_related("company"),
        pk=pk,
    )

    return render(request, "parties/supplier_detail.html", {
        "supplier": supplier,
    })


@require_POST
def supplier_delete(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    supplier_name = supplier.name

    try:
        supplier.delete()

        messages.success(
            request,
            f"Supplier '{supplier_name}' deleted successfully."
        )

    except ProtectedError:
        messages.error(
            request,
            f"Cannot delete '{supplier_name}' because it is already used in purchase records."
        )

    return redirect("parties:supplier_list")


# =========================
# CUSTOMER VIEWS
# =========================

def customer_list(request):
    search_query = request.GET.get("search", "").strip()
    company_id = request.GET.get("company", "")
    status = request.GET.get("status", "")

    customers = Customer.objects.select_related(
        "company"
    ).order_by("company__name", "name")

    if search_query:
        customers = customers.filter(
            Q(code__icontains=search_query) |
            Q(name__icontains=search_query) |
            Q(contact_person__icontains=search_query) |
            Q(phone__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    if company_id:
        customers = customers.filter(company_id=company_id)

    if status == "active":
        customers = customers.filter(is_active=True)
    elif status == "inactive":
        customers = customers.filter(is_active=False)

    context = {
        "customers": customers,
        "search_query": search_query,
        "selected_company": company_id,
        "selected_status": status,
        "companies": Customer._meta.get_field(
            "company"
        ).related_model.objects.filter(
            is_active=True
        ).order_by("name"),
        "total_customers": customers.count(),
    }

    return render(request, "parties/customer_list.html", context)


def customer_create(request):
    if request.method == "POST":
        form = CustomerForm(request.POST)

        if form.is_valid():
            customer = form.save()

            messages.success(
                request,
                f"Customer '{customer.name}' created successfully."
            )

            return redirect("parties:customer_list")
    else:
        form = CustomerForm()

    return render(request, "parties/customer_form.html", {
        "form": form,
        "page_title": "Add Customer",
        "submit_label": "Save Customer",
    })


def customer_edit(request, pk):
    customer = get_object_or_404(Customer, pk=pk)

    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                f"Customer '{customer.name}' updated successfully."
            )

            return redirect("parties:customer_list")
    else:
        form = CustomerForm(instance=customer)

    return render(request, "parties/customer_form.html", {
        "form": form,
        "page_title": "Edit Customer",
        "submit_label": "Update Customer",
        "customer": customer,
    })


def customer_detail(request, pk):
    customer = get_object_or_404(
        Customer.objects.select_related("company"),
        pk=pk,
    )

    return render(request, "parties/customer_detail.html", {
        "customer": customer,
    })


@require_POST
def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    customer_name = customer.name

    try:
        customer.delete()

        messages.success(
            request,
            f"Customer '{customer_name}' deleted successfully."
        )

    except ProtectedError:
        messages.error(
            request,
            f"Cannot delete '{customer_name}' because it is already used in sales records."
        )

    return redirect("parties:customer_list")
