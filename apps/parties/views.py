
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.views.decorators.http import require_POST

from .models import Supplier
from .forms import SupplierForm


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
        "companies": Supplier._meta.get_field("company").related_model.objects.filter(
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
