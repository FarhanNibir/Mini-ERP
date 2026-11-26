
import uuid
from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.views.decorators.http import require_POST
from django.db.models.deletion import ProtectedError
from django.http import JsonResponse

from apps.core.models import Company
from apps.catalog.models import Product
from apps.inventory.models import StockMovement, StockMovementItem
from apps.inventory.services import post_stock_movement

from .models import (
    PurchaseOrder,
    PurchaseInvoice,
)

from .forms import (
    PurchaseOrderForm,
    PurchaseOrderItemFormSet,
    PurchaseInvoiceForm,
    PurchaseInvoiceItemFormSet,
)


# =========================================================
# NUMBER GENERATORS
# =========================================================

def generate_purchase_order_number(company, order_date):
    return (
        f"PO-{order_date:%Y%m}-"
        f"{uuid.uuid4().hex[:8].upper()}"
    )


def generate_purchase_invoice_number(company, invoice_date):
    return (
        f"PI-{invoice_date:%Y%m}-"
        f"{uuid.uuid4().hex[:8].upper()}"
    )


# =========================================================
# VALIDATE ORDER PRODUCTS
# =========================================================

def validate_purchase_order_products(formset, company):

    is_valid = True

    for item_form in formset.forms:

        if not hasattr(item_form, "cleaned_data"):
            continue

        cleaned_data = item_form.cleaned_data

        if not cleaned_data or cleaned_data.get("DELETE"):
            continue

        product = cleaned_data.get("product")

        if product and product.company_id != company.id:

            item_form.add_error(
                "product",
                "This product does not belong to the selected company."
            )

            is_valid = False

    return is_valid


# =========================================================
# VALIDATE INVOICE PRODUCTS
# =========================================================

def validate_purchase_invoice_products(formset, company):

    is_valid = True

    for item_form in formset.forms:

        if not hasattr(item_form, "cleaned_data"):
            continue

        cleaned_data = item_form.cleaned_data

        if not cleaned_data or cleaned_data.get("DELETE"):
            continue

        product = cleaned_data.get("product")

        if product and product.company_id != company.id:

            item_form.add_error(
                "product",
                "This product does not belong to the selected company."
            )

            is_valid = False

    return is_valid


# =========================================================
# PURCHASE ORDER LIST
# =========================================================

def purchase_order_list(request):

    search_query = request.GET.get("search", "").strip()
    status = request.GET.get("status", "")
    company_id = request.GET.get("company", "")

    orders = PurchaseOrder.objects.select_related(
        "company",
        "supplier",
        "warehouse",
    ).order_by("-order_date", "-id")

    if search_query:

        orders = orders.filter(
            Q(order_no__icontains=search_query) |
            Q(supplier__name__icontains=search_query) |
            Q(reference_no__icontains=search_query)
        )

    if status:
        orders = orders.filter(status=status)

    if company_id:
        orders = orders.filter(company_id=company_id)

    context = {
        "orders": orders,
        "search_query": search_query,
        "selected_status": status,
        "selected_company": company_id,
        "statuses": PurchaseOrder.Status.choices,
        "companies": Company.objects.filter(
            is_active=True
        ).order_by("name"),
        "total_orders": orders.count(),
    }

    return render(
        request,
        "purchases/purchase_order_list.html",
        context,
    )


# =========================================================
# PURCHASE ORDER CREATE
# =========================================================

@transaction.atomic
def purchase_order_create(request):

    if request.method == "POST":

        form = PurchaseOrderForm(request.POST)

        formset = PurchaseOrderItemFormSet(
            request.POST,
            instance=PurchaseOrder(),
            prefix="items",
        )

        if form.is_valid():

            order = form.save(commit=False)

            order.order_no = generate_purchase_order_number(
                order.company,
                order.order_date,
            )

            formset.instance = order

            if (
                formset.is_valid()
                and validate_purchase_order_products(
                    formset,
                    order.company,
                )
            ):

                try:

                    order.full_clean()
                    order.save()

                    formset.instance = order
                    formset.save()

                    calculate_purchase_order_total(order)

                    messages.success(
                        request,
                        f"Purchase Order '{order.order_no}' created successfully.",
                    )

                    return redirect(
                        "purchases:purchase_order_detail",
                        pk=order.pk,
                    )

                except ValidationError as error:

                    form.add_error(None, error)

    else:

        form = PurchaseOrderForm()

        formset = PurchaseOrderItemFormSet(
            instance=PurchaseOrder(),
            prefix="items",
        )

    return render(
        request,
        "purchases/purchase_order_form.html",
        {
            "form": form,
            "formset": formset,
            "page_title": "Create Purchase Order",
            "submit_label": "Save Purchase Order",
        },
    )


# =========================================================
# PURCHASE ORDER EDIT
# =========================================================

@transaction.atomic
def purchase_order_edit(request, pk):

    order = get_object_or_404(
        PurchaseOrder.objects.select_for_update(),
        pk=pk,
    )

    if order.status != PurchaseOrder.Status.DRAFT:

        messages.error(
            request,
            "Only draft purchase orders can be edited.",
        )

        return redirect(
            "purchases:purchase_order_detail",
            pk=pk,
        )

    if request.method == "POST":

        form = PurchaseOrderForm(
            request.POST,
            instance=order,
        )

        formset = PurchaseOrderItemFormSet(
            request.POST,
            instance=order,
            prefix="items",
        )

        if (
            form.is_valid()
            and formset.is_valid()
            and validate_purchase_order_products(
                formset,
                form.cleaned_data["company"],
            )
        ):

            try:

                updated_order = form.save(commit=False)

                updated_order.full_clean()
                updated_order.save()

                formset.instance = updated_order
                formset.save()

                calculate_purchase_order_total(updated_order)

                messages.success(
                    request,
                    "Purchase Order updated successfully.",
                )

                return redirect(
                    "purchases:purchase_order_detail",
                    pk=pk,
                )

            except ValidationError as error:

                form.add_error(None, error)

    else:

        form = PurchaseOrderForm(instance=order)

        formset = PurchaseOrderItemFormSet(
            instance=order,
            prefix="items",
        )

    return render(
        request,
        "purchases/purchase_order_form.html",
        {
            "form": form,
            "formset": formset,
            "page_title": "Edit Purchase Order",
            "submit_label": "Update Purchase Order",
            "order": order,
        },
    )


# =========================================================
# CALCULATE PURCHASE ORDER TOTAL
# =========================================================

def calculate_purchase_order_total(order):

    items = order.items.all()

    subtotal = Decimal("0.00")
    discount = Decimal("0.00")

    for item in items:

        subtotal += item.gross_amount
        discount += item.discount_amount

    order.subtotal = subtotal
    order.discount_amount = discount
    order.tax_amount = Decimal("0.00")
    order.total_amount = subtotal - discount

    order.save(
        update_fields=[
            "subtotal",
            "discount_amount",
            "tax_amount",
            "total_amount",
            "updated_at",
        ]
    )

    return order


# =========================================================
# PURCHASE ORDER DETAIL
# =========================================================

def purchase_order_detail(request, pk):

    order = get_object_or_404(
        PurchaseOrder.objects.select_related(
            "company",
            "supplier",
            "warehouse",
        ).prefetch_related(
            "items__product",
        ),
        pk=pk,
    )

    items = list(order.items.all())

    return render(
        request,
        "purchases/purchase_order_detail.html",
        {
            "order": order,
            "items": items,
        },
    )


# =========================================================
# PURCHASE ORDER STATUS UPDATE
# =========================================================

@require_POST
def purchase_order_update_status(request, pk):

    order = get_object_or_404(
        PurchaseOrder,
        pk=pk,
    )

    new_status = request.POST.get("status")

    allowed_transitions = {
        PurchaseOrder.Status.DRAFT: [
            PurchaseOrder.Status.SENT,
            PurchaseOrder.Status.CANCELLED,
        ],
        PurchaseOrder.Status.SENT: [
            PurchaseOrder.Status.CANCELLED,
        ],
    }

    if new_status not in allowed_transitions.get(
        order.status,
        [],
    ):

        messages.error(
            request,
            "This status change is not allowed.",
        )

        return redirect(
            "purchases:purchase_order_detail",
            pk=pk,
        )

    order.status = new_status

    order.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    messages.success(
        request,
        f"Purchase Order status changed to {order.get_status_display()}.",
    )

    return redirect(
        "purchases:purchase_order_detail",
        pk=pk,
    )


# =========================================================
# PURCHASE ORDER DELETE
# =========================================================

@require_POST
def purchase_order_delete(request, pk):

    order = get_object_or_404(
        PurchaseOrder,
        pk=pk,
    )

    if order.status != PurchaseOrder.Status.DRAFT:

        messages.error(
            request,
            "Only draft purchase orders can be deleted.",
        )

        return redirect(
            "purchases:purchase_order_detail",
            pk=pk,
        )

    order_no = order.order_no

    try:

        order.delete()

        messages.success(
            request,
            f"Purchase Order '{order_no}' deleted successfully.",
        )

    except ProtectedError:

        messages.error(
            request,
            "This Purchase Order is already linked to purchase records.",
        )

    return redirect(
        "purchases:purchase_order_list",
    )


# =========================================================
# PURCHASE ORDER PRODUCT OPTIONS (AJAX)
# =========================================================

def purchase_order_product_options(request):

    company_id = request.GET.get("company")

    if not company_id:
        return JsonResponse({"products": []})

    products = Product.objects.filter(
        company_id=company_id,
        is_active=True,
    ).order_by("name").values(
        "id",
        "name",
        "sku",
    )

    return JsonResponse({
        "products": list(products),
    })


# =========================================================
# CALCULATE PURCHASE INVOICE TOTAL
# =========================================================

def calculate_purchase_invoice_total(invoice):

    items = invoice.items.all()

    subtotal = Decimal("0.00")
    discount = Decimal("0.00")
    tax = Decimal("0.00")
    total = Decimal("0.00")

    for item in items:

        subtotal += item.gross_amount
        discount += item.discount_amount
        tax += item.tax_amount
        total += item.line_total

    invoice.subtotal = subtotal
    invoice.discount_amount = discount
    invoice.tax_amount = tax
    invoice.total_amount = total

    invoice.save(
        update_fields=[
            "subtotal",
            "discount_amount",
            "tax_amount",
            "total_amount",
            "updated_at",
        ]
    )

    return invoice


# =========================================================
# PURCHASE INVOICE LIST
# =========================================================

def purchase_invoice_list(request):

    search_query = request.GET.get("search", "").strip()
    status = request.GET.get("status", "")
    company_id = request.GET.get("company", "")

    invoices = PurchaseInvoice.objects.select_related(
        "company",
        "supplier",
        "warehouse",
        "purchase_order",
    ).order_by("-invoice_date", "-id")

    if search_query:

        invoices = invoices.filter(
            Q(invoice_no__icontains=search_query) |
            Q(supplier_invoice_no__icontains=search_query) |
            Q(supplier__name__icontains=search_query) |
            Q(reference_no__icontains=search_query)
        )

    if status:
        invoices = invoices.filter(status=status)

    if company_id:
        invoices = invoices.filter(company_id=company_id)

    context = {
        "invoices": invoices,
        "search_query": search_query,
        "selected_status": status,
        "selected_company": company_id,
        "statuses": PurchaseInvoice.Status.choices,
        "companies": Company.objects.filter(
            is_active=True
        ).order_by("name"),
        "total_invoices": invoices.count(),
    }

    return render(
        request,
        "purchases/purchase_invoice_list.html",
        context,
    )


# =========================================================
# PURCHASE ORDER DATA FOR INVOICE FORM
# =========================================================

def get_purchase_orders_data(form):

    purchase_orders_data = {}

    orders = (
        form.fields["purchase_order"]
        .queryset
        .select_related(
            "company",
            "supplier",
            "warehouse",
        )
        .prefetch_related("items")
    )

    for order in orders:

        purchase_orders_data[str(order.pk)] = {

            "company": str(order.company_id),

            "supplier": str(order.supplier_id),

            "warehouse": str(order.warehouse_id),

            "items": [
                {
                    "product": str(item.product_id),
                    "quantity": str(item.quantity),
                    "unit_cost": str(item.unit_cost),
                    "discount_percent": str(item.discount_percent),
                }
                for item in order.items.all()
            ],
        }

    return purchase_orders_data


# =========================================================
# PURCHASE INVOICE CREATE
# =========================================================

@transaction.atomic
def purchase_invoice_create(request):

    if request.method == "POST":

        form = PurchaseInvoiceForm(request.POST)

        formset = PurchaseInvoiceItemFormSet(
            request.POST,
            instance=PurchaseInvoice(),
            prefix="items",
        )

        if form.is_valid():

            invoice = form.save(commit=False)

            invoice.invoice_no = generate_purchase_invoice_number(
                invoice.company,
                invoice.invoice_date,
            )

            formset.instance = invoice

            if (
                formset.is_valid()
                and validate_purchase_invoice_products(
                    formset,
                    invoice.company,
                )
            ):

                try:

                    invoice.full_clean()
                    invoice.save()

                    formset.instance = invoice
                    formset.save()

                    calculate_purchase_invoice_total(invoice)

                    messages.success(
                        request,
                        f"Purchase Invoice '{invoice.invoice_no}' created successfully.",
                    )

                    return redirect(
                        "purchases:purchase_invoice_detail",
                        pk=invoice.pk,
                    )

                except ValidationError as error:

                    form.add_error(None, error)

    else:

        form = PurchaseInvoiceForm()

        formset = PurchaseInvoiceItemFormSet(
            instance=PurchaseInvoice(),
            prefix="items",
        )

    context = {
        "form": form,
        "formset": formset,
        "page_title": "Create Purchase Invoice",
        "submit_label": "Save Purchase Invoice",
        "purchase_orders_data": get_purchase_orders_data(form),
    }

    return render(
        request,
        "purchases/purchase_invoice_form.html",
        context,
    )


# =========================================================
# PURCHASE INVOICE EDIT
# =========================================================

@transaction.atomic
def purchase_invoice_edit(request, pk):

    invoice = get_object_or_404(
        PurchaseInvoice.objects.select_for_update(),
        pk=pk,
    )

    if invoice.status != PurchaseInvoice.Status.DRAFT:

        messages.error(
            request,
            "Only draft purchase invoices can be edited.",
        )

        return redirect(
            "purchases:purchase_invoice_detail",
            pk=pk,
        )

    if request.method == "POST":

        form = PurchaseInvoiceForm(
            request.POST,
            instance=invoice,
        )

        formset = PurchaseInvoiceItemFormSet(
            request.POST,
            instance=invoice,
            prefix="items",
        )

        if (
            form.is_valid()
            and formset.is_valid()
            and validate_purchase_invoice_products(
                formset,
                form.cleaned_data["company"],
            )
        ):

            try:

                updated_invoice = form.save(commit=False)

                updated_invoice.full_clean()
                updated_invoice.save()

                formset.instance = updated_invoice
                formset.save()

                calculate_purchase_invoice_total(updated_invoice)

                messages.success(
                    request,
                    "Purchase Invoice updated successfully.",
                )

                return redirect(
                    "purchases:purchase_invoice_detail",
                    pk=pk,
                )

            except ValidationError as error:

                form.add_error(None, error)

    else:

        form = PurchaseInvoiceForm(instance=invoice)

        formset = PurchaseInvoiceItemFormSet(
            instance=invoice,
            prefix="items",
        )

    context = {
        "form": form,
        "formset": formset,
        "page_title": "Edit Purchase Invoice",
        "submit_label": "Update Purchase Invoice",
        "invoice": invoice,
        "purchase_orders_data": get_purchase_orders_data(form),
    }

    return render(
        request,
        "purchases/purchase_invoice_form.html",
        context,
    )


# =========================================================
# PURCHASE INVOICE DETAIL
# =========================================================

def purchase_invoice_detail(request, pk):

    invoice = get_object_or_404(
        PurchaseInvoice.objects.select_related(
            "company",
            "supplier",
            "warehouse",
            "purchase_order",
        ).prefetch_related(
            "items__product",
        ),
        pk=pk,
    )

    items = list(invoice.items.all())

    return render(
        request,
        "purchases/purchase_invoice_detail.html",
        {
            "invoice": invoice,
            "items": items,
        },
    )


# =========================================================
# PURCHASE INVOICE POST
# =========================================================

@require_POST
@transaction.atomic
def purchase_invoice_post(request, pk):

    invoice = get_object_or_404(
        PurchaseInvoice.objects.select_for_update().select_related(
            "company",
            "supplier",
            "warehouse",
        ).prefetch_related(
            "items__product",
        ),
        pk=pk,
    )

    if invoice.status != PurchaseInvoice.Status.DRAFT:

        messages.error(
            request,
            "Only draft purchase invoices can be posted.",
        )

        return redirect(
            "purchases:purchase_invoice_detail",
            pk=pk,
        )

    items = list(invoice.items.all())

    if not items:

        messages.error(
            request,
            "Cannot post an invoice without items.",
        )

        return redirect(
            "purchases:purchase_invoice_detail",
            pk=pk,
        )

    try:

        # Create an incoming stock movement for this invoice.
        movement = StockMovement.objects.create(
            company=invoice.company,
            movement_no=(
                f"SM-{invoice.invoice_date:%Y%m%d}-"
                f"{uuid.uuid4().hex[:8].upper()}"
            ),
            movement_type=StockMovement.MovementType.IN,
            movement_date=invoice.invoice_date,
            destination_warehouse=invoice.warehouse,
            reference_no=invoice.invoice_no,
            notes=f"Stock received against Purchase Invoice {invoice.invoice_no}",
            status=StockMovement.Status.DRAFT,
        )

        # Add invoice products to the stock movement.
        for item in items:

            if item.product.company_id != invoice.company_id:

                raise ValidationError(
                    f"Product '{item.product.name}' does not belong to this company."
                )

            StockMovementItem.objects.create(
                movement=movement,
                product=item.product,
                quantity=item.quantity,
                unit_cost=item.unit_cost,
            )

        # Post movement through the existing inventory service.
        post_stock_movement(movement.pk)

        # Update invoice status only after successful stock posting.
        invoice.status = PurchaseInvoice.Status.POSTED

        invoice.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )

        messages.success(
            request,
            f"Purchase Invoice '{invoice.invoice_no}' posted successfully. Stock updated.",
        )

    except (ValidationError, ValueError) as error:

        messages.error(
            request,
            f"Unable to post invoice: {error}",
        )

    return redirect(
        "purchases:purchase_invoice_detail",
        pk=pk,
    )


# =========================================================
# PURCHASE INVOICE CANCEL
# =========================================================

@require_POST
def purchase_invoice_cancel(request, pk):

    invoice = get_object_or_404(
        PurchaseInvoice,
        pk=pk,
    )

    if invoice.status != PurchaseInvoice.Status.DRAFT:

        messages.error(
            request,
            "Only draft purchase invoices can be cancelled.",
        )

        return redirect(
            "purchases:purchase_invoice_detail",
            pk=pk,
        )

    invoice.status = PurchaseInvoice.Status.CANCELLED

    invoice.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    messages.success(
        request,
        "Purchase Invoice cancelled successfully.",
    )

    return redirect(
        "purchases:purchase_invoice_detail",
        pk=pk,
    )


# =========================================================
# PURCHASE INVOICE DELETE
# =========================================================

@require_POST
def purchase_invoice_delete(request, pk):

    invoice = get_object_or_404(
        PurchaseInvoice,
        pk=pk,
    )

    if invoice.status != PurchaseInvoice.Status.DRAFT:

        messages.error(
            request,
            "Only draft purchase invoices can be deleted.",
        )

        return redirect(
            "purchases:purchase_invoice_detail",
            pk=pk,
        )

    invoice_no = invoice.invoice_no

    try:

        invoice.delete()

        messages.success(
            request,
            f"Purchase Invoice '{invoice_no}' deleted successfully.",
        )

    except ProtectedError:

        messages.error(
            request,
            "This invoice is linked to other records and cannot be deleted.",
        )

    return redirect(
        "purchases:purchase_invoice_list",
    )


# =========================================================
# PURCHASE INVOICE PRODUCT OPTIONS (AJAX)
# =========================================================

def purchase_invoice_product_options(request):

    company_id = request.GET.get("company")

    if not company_id:
        return JsonResponse({"products": []})

    products = Product.objects.filter(
        company_id=company_id,
        is_active=True,
    ).order_by("name").values(
        "id",
        "name",
        "sku",
    )

    return JsonResponse({
        "products": list(products),
    })
