
from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.db.models import Count
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError

from apps.core.models import Company

from .models import SalesOrder, SalesOrderItem,  SalesInvoice, SalesInvoiceItem
from .forms import SalesOrderForm, SalesOrderItemFormSet,  SalesInvoiceForm, SalesInvoiceItemFormSet

from django.http import JsonResponse
from django.views.decorators.http import require_GET
from apps.catalog.models import Product
from django.db import transaction

from django.db.models import Sum

# =========================
# HELPER FUNCTIONS
# =========================

def generate_sales_order_number(company, order_date):
    """
    Generate company-wise monthly order numbers.

    Example: SO-202612-0001
    """

    prefix = f"SO-{order_date:%Y%m}-"

    last_order = SalesOrder.objects.filter(
        company=company,
        order_date__year=order_date.year,
        order_date__month=order_date.month,
        order_no__startswith=prefix,
    ).order_by("-order_no").first()

    if last_order:
        try:
            last_number = int(last_order.order_no.split("-")[-1])
        except (ValueError, IndexError):
            last_number = 0
    else:
        last_number = 0

    return f"{prefix}{last_number + 1:04d}"


def calculate_sales_order_total(sales_order):
    """
    Calculate and save Sales Order totals.
    """

    subtotal = Decimal("0.00")
    discount_amount = Decimal("0.00")

    for item in sales_order.items.all():
        subtotal += item.gross_amount
        discount_amount += item.discount_amount

    tax_amount = Decimal("0.00")
    total_amount = subtotal - discount_amount + tax_amount

    sales_order.subtotal = subtotal
    sales_order.discount_amount = discount_amount
    sales_order.tax_amount = tax_amount
    sales_order.total_amount = total_amount

    sales_order.save(update_fields=[
        "subtotal",
        "discount_amount",
        "tax_amount",
        "total_amount",
        "updated_at",
    ])

    return sales_order


def validate_sales_order_items(formset, company):
    """
    Ensure all selected products belong to the selected company.
    """

    errors = []

    for form in formset:
        if not hasattr(form, "cleaned_data"):
            continue

        if form.cleaned_data.get("DELETE"):
            continue

        product = form.cleaned_data.get("product")

        if product and product.company_id != company.id:
            errors.append(
                f"Product '{product.name}' does not belong to the selected company."
            )

    return errors


# =========================
# SALES ORDER LIST
# =========================

def sales_order_list(request):
    search_query = request.GET.get("search", "").strip()
    company_id = request.GET.get("company", "")
    status = request.GET.get("status", "")

    orders = SalesOrder.objects.select_related(
        "company",
        "customer",
        "warehouse",
    ).order_by("-order_date", "-id")

    if search_query:
        orders = orders.filter(
            Q(order_no__icontains=search_query) |
            Q(customer__name__icontains=search_query) |
            Q(customer__code__icontains=search_query) |
            Q(reference_no__icontains=search_query)
        )

    if company_id:
        orders = orders.filter(company_id=company_id)

    if status:
        orders = orders.filter(status=status)

    context = {
        "orders": orders,
        "search_query": search_query,
        "selected_company": company_id,
        "selected_status": status,
        "companies": Company.objects.filter(
            is_active=True
        ).order_by("name"),
        "statuses": SalesOrder.Status.choices,
        "total_orders": orders.count(),
    }

    return render(request, "sales/sales_order_list.html", context)


# =========================
# SALES ORDER CREATE
# =========================

@transaction.atomic
def sales_order_create(request):

    if request.method == "POST":
        form = SalesOrderForm(request.POST)
        formset = SalesOrderItemFormSet(
            request.POST,
            prefix="items",
        )

        if form.is_valid() and formset.is_valid():

            company = form.cleaned_data["company"]
            order_date = form.cleaned_data["order_date"]

            item_errors = validate_sales_order_items(
                formset,
                company,
            )

            if item_errors:
                for error in item_errors:
                    messages.error(request, error)

            else:
                # Lock company row to reduce duplicate monthly order numbers.
                company = Company.objects.select_for_update().get(
                    pk=company.pk
                )

                sales_order = form.save(commit=False)
                sales_order.order_no = generate_sales_order_number(
                    company,
                    order_date,
                )
                sales_order.status = SalesOrder.Status.DRAFT

                sales_order.full_clean()
                sales_order.save()

                formset.instance = sales_order
                formset.save()

                calculate_sales_order_total(sales_order)

                messages.success(
                    request,
                    f"Sales Order '{sales_order.order_no}' created successfully."
                )

                return redirect(
                    "sales:sales_order_detail",
                    pk=sales_order.pk,
                )

    else:
        form = SalesOrderForm(initial={
            "order_date": timezone.localdate(),
        })
        formset = SalesOrderItemFormSet(prefix="items")

    return render(request, "sales/sales_order_form.html", {
        "form": form,
        "formset": formset,
        "page_title": "Create Sales Order",
        "submit_label": "Save Sales Order",
    })


# =========================
# SALES ORDER EDIT
# =========================

@transaction.atomic
def sales_order_edit(request, pk):

    sales_order = get_object_or_404(
        SalesOrder.objects.select_related(
            "company",
            "customer",
            "warehouse",
        ),
        pk=pk,
    )

    if sales_order.status != SalesOrder.Status.DRAFT:
        messages.error(
            request,
            "Only draft Sales Orders can be edited."
        )
        return redirect(
            "sales:sales_order_detail",
            pk=sales_order.pk,
        )

    if request.method == "POST":
        form = SalesOrderForm(
            request.POST,
            instance=sales_order,
        )

        formset = SalesOrderItemFormSet(
            request.POST,
            instance=sales_order,
            prefix="items",
        )

        if form.is_valid() and formset.is_valid():

            company = form.cleaned_data["company"]

            item_errors = validate_sales_order_items(
                formset,
                company,
            )

            if item_errors:
                for error in item_errors:
                    messages.error(request, error)

            else:
                updated_order = form.save(commit=False)
                updated_order.order_no = sales_order.order_no
                updated_order.status = sales_order.status

                updated_order.full_clean()
                updated_order.save()

                formset.instance = updated_order
                formset.save()

                calculate_sales_order_total(updated_order)

                messages.success(
                    request,
                    f"Sales Order '{updated_order.order_no}' updated successfully."
                )

                return redirect(
                    "sales:sales_order_detail",
                    pk=updated_order.pk,
                )

    else:
        form = SalesOrderForm(instance=sales_order)

        formset = SalesOrderItemFormSet(
            instance=sales_order,
            prefix="items",
        )

    return render(request, "sales/sales_order_form.html", {
        "form": form,
        "formset": formset,
        "sales_order": sales_order,
        "page_title": "Edit Sales Order",
        "submit_label": "Update Sales Order",
    })


# =========================
# SALES ORDER DETAIL
# =========================

def sales_order_detail(request, pk):

    sales_order = get_object_or_404(
        SalesOrder.objects.select_related(
            "company",
            "customer",
            "warehouse",
        ).prefetch_related(
            "items__product",
        ),
        pk=pk,
    )

    return render(request, "sales/sales_order_detail.html", {
        "sales_order": sales_order,
    })


# =========================
# CONFIRM SALES ORDER
# =========================

@require_POST
def sales_order_confirm(request, pk):

    sales_order = get_object_or_404(
        SalesOrder,
        pk=pk,
    )

    if sales_order.status != SalesOrder.Status.DRAFT:
        messages.error(
            request,
            "Only draft Sales Orders can be confirmed."
        )

    elif not sales_order.items.exists():
        messages.error(
            request,
            "Cannot confirm an order without products."
        )

    else:
        sales_order.status = SalesOrder.Status.CONFIRMED
        sales_order.save(update_fields=[
            "status",
            "updated_at",
        ])

        messages.success(
            request,
            f"Sales Order '{sales_order.order_no}' confirmed successfully."
        )

    return redirect(
        "sales:sales_order_detail",
        pk=sales_order.pk,
    )


# =========================
# SALES ORDER DELETE
# =========================

@require_POST
def sales_order_delete(request, pk):

    sales_order = get_object_or_404(
        SalesOrder,
        pk=pk,
    )

    if sales_order.status != SalesOrder.Status.DRAFT:
        messages.error(
            request,
            "Only draft Sales Orders can be deleted."
        )
        return redirect(
            "sales:sales_order_detail",
            pk=sales_order.pk,
        )

    order_no = sales_order.order_no

    try:
        sales_order.delete()

        messages.success(
            request,
            f"Sales Order '{order_no}' deleted successfully."
        )

    except ProtectedError:
        messages.error(
            request,
            f"Cannot delete '{order_no}' because it is already used in other records."
        )

    return redirect("sales:sales_order_list")

@require_GET
def product_selling_price(request, product_id):
    company_id = request.GET.get("company_id")

    if not company_id:
        return JsonResponse(
            {"error": "Please select a company first."},
            status=400
        )

    product = get_object_or_404(
        Product,
        pk=product_id,
        company_id=company_id,
        is_active=True
    )

    return JsonResponse({
        "selling_price": str(product.selling_price)
    })
def generate_sales_invoice_number(company, invoice_date):
    prefix = f"SI-{invoice_date.strftime('%Y%m')}-"

    last_invoice = (
        SalesInvoice.objects
        .filter(
            company=company,
            invoice_no__startswith=prefix
        )
        .order_by("-invoice_no")
        .first()
    )

    if last_invoice:
        last_number = int(last_invoice.invoice_no.split("-")[-1])
        next_number = last_number + 1
    else:
        next_number = 1

    return f"{prefix}{next_number:03d}"
def calculate_sales_invoice_total(invoice):
    items = invoice.items.all()

    subtotal = sum(
        (item.gross_amount for item in items),
        start=0
    )

    discount_amount = sum(
        (item.discount_amount for item in items),
        start=0
    )

    invoice.subtotal = subtotal
    invoice.discount_amount = discount_amount
    invoice.tax_amount = 0
    invoice.total_amount = subtotal - discount_amount

    invoice.save(update_fields=[
        "subtotal",
        "discount_amount",
        "tax_amount",
        "total_amount",
        "updated_at",
    ])
def sales_invoice_list(request):
    invoices = SalesInvoice.objects.select_related(
        "company",
        "customer",
        "warehouse",
        "sales_order",
    ).all()

    return render(
        request,
        "sales/sales_invoice_list.html",
        {
            "invoices": invoices,
        }
    )

@transaction.atomic
def sales_invoice_create(request):
    if request.method == "POST":
        form = SalesInvoiceForm(request.POST)
        formset = SalesInvoiceItemFormSet(
            request.POST,
            prefix="items"
        )

        if form.is_valid() and formset.is_valid():

            company = form.cleaned_data["company"]
            invoice_date = form.cleaned_data["invoice_date"]

            invoice = form.save(commit=False)

            invoice.invoice_no = generate_sales_invoice_number(
                company,
                invoice_date
            )

            invoice.status = SalesInvoice.Status.DRAFT
            invoice.full_clean()
            invoice.save()

            formset.instance = invoice
            formset.save()

            calculate_sales_invoice_total(invoice)

            messages.success(
                request,
                "Sales Invoice created successfully."
            )

            return redirect(
                "sales:sales_invoice_detail",
                pk=invoice.pk
            )

    else:
        form = SalesInvoiceForm(initial={
            "invoice_date": timezone.localdate()
        })

        formset = SalesInvoiceItemFormSet(prefix="items")

    return render(
        request,
        "sales/sales_invoice_form.html",
        {
            "form": form,
            "formset": formset,
            "title": "Create Sales Invoice",
        }
    )

@transaction.atomic
def sales_invoice_edit(request, pk):
    invoice = get_object_or_404(
        SalesInvoice,
        pk=pk,
        status=SalesInvoice.Status.DRAFT
    )

    if request.method == "POST":
        form = SalesInvoiceForm(
            request.POST,
            instance=invoice
        )

        formset = SalesInvoiceItemFormSet(
            request.POST,
            instance=invoice,
            prefix="items"
        )

        if form.is_valid() and formset.is_valid():

            invoice = form.save(commit=False)
            invoice.full_clean()
            invoice.save()

            formset.instance = invoice
            formset.save()

            calculate_sales_invoice_total(invoice)

            messages.success(
                request,
                "Sales Invoice updated successfully."
            )

            return redirect(
                "sales:sales_invoice_detail",
                pk=invoice.pk
            )

    else:
        form = SalesInvoiceForm(instance=invoice)

        formset = SalesInvoiceItemFormSet(
            instance=invoice,
            prefix="items"
        )

    return render(
        request,
        "sales/sales_invoice_form.html",
        {
            "form": form,
            "formset": formset,
            "invoice": invoice,
            "title": "Edit Sales Invoice",
        }
    )

def sales_invoice_detail(request, pk):
    invoice = get_object_or_404(
        SalesInvoice.objects.select_related(
            "company",
            "customer",
            "warehouse",
            "sales_order",
        ).prefetch_related("items__product"),
        pk=pk
    )

    return render(
        request,
        "sales/sales_invoice_detail.html",
        {
            "invoice": invoice,
        }
    )

def validate_sales_invoice_items(formset, company):
    from django.core.exceptions import ValidationError

    errors = []

    for item_form in formset:
        if not item_form.cleaned_data:
            continue

        if item_form.cleaned_data.get("DELETE"):
            continue

        product = item_form.cleaned_data.get("product")

        if product and product.company_id != company.id:
            errors.append(
                f"{product.name} does not belong to the selected company."
            )

    if errors:
        raise ValidationError(errors)

@require_GET
def sales_order_invoice_data(request, pk):
    sales_order = get_object_or_404(
        SalesOrder.objects.select_related(
            "company",
            "customer",
            "warehouse",
        ).prefetch_related(
            "items__product"
        ),
        pk=pk,
    )

    # Only confirmed or partially invoiced orders can be invoiced.
    if sales_order.status not in [
        SalesOrder.Status.CONFIRMED,
        SalesOrder.Status.PARTIAL,
    ]:
        return JsonResponse(
            {"error": "This Sales Order is not available for invoicing."},
            status=400,
        )

    items = []

    for order_item in sales_order.items.all():

        # Count quantities from posted invoices only.
        invoiced_quantity = (
            order_item.invoice_items.filter(
                sales_invoice__status=SalesInvoice.Status.POSTED
            ).aggregate(
                total=Sum("quantity")
            )["total"] or Decimal("0")
        )

        remaining_quantity = (
            order_item.quantity - invoiced_quantity
        )

        if remaining_quantity <= 0:
            continue

        items.append({
            "sales_order_item_id": order_item.id,
            "product_id": order_item.product_id,
            "product_name": order_item.product.name,
            "quantity": str(remaining_quantity),
            "unit_price": str(order_item.unit_price),
            "discount_percent": str(order_item.discount_percent),
        })

    return JsonResponse({
        "id": sales_order.id,
        "order_no": sales_order.order_no,
        "company_id": sales_order.company_id,
        "customer_id": sales_order.customer_id,
        "customer_name": sales_order.customer.name,
        "warehouse_id": sales_order.warehouse_id,
        "warehouse_name": str(sales_order.warehouse),
        "reference_no": sales_order.reference_no,
        "notes": sales_order.notes,
        "items": items,
    })