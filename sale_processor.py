from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from .models import Sale, SaleItem, Stock


@transaction.atomic
def create_sale(
    shop,
    product,
    quantity,
    unit_price,
    invoice_number,
    customer=None,
    gst_rate=None,
    discount=None,
):
    """
    Create a sale and automatically reduce stock.

    Example:

        create_sale(
            shop=shop,
            product=product,
            quantity=3,
            unit_price=Decimal("66.67"),
            invoice_number="SALE-1001"
        )

    """

    quantity = Decimal(str(quantity))
    unit_price = Decimal(str(unit_price))

    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")

    if unit_price < 0:
        raise ValueError("Unit price cannot be negative.")

    # ---------------------------------------------------------
    # Get stock row
    # ---------------------------------------------------------

    stock = (
        Stock.objects
        .select_for_update()
        .filter(
            shop=shop,
            product=product,
        )
        .first()
    )

    if stock is None:
        raise ValueError(
            f"No stock record found for {product.name}."
        )

    # ---------------------------------------------------------
    # Check available stock
    # ---------------------------------------------------------

    available_stock = (
        stock.quantity - stock.reserved_quantity
    )

    if quantity > available_stock:
        raise ValueError(
            f"Insufficient stock for {product.name}. "
            f"Available: {available_stock}, "
            f"Requested: {quantity}"
        )

    # ---------------------------------------------------------
    # Calculate item total
    # ---------------------------------------------------------

    discount = (
        Decimal(str(discount))
        if discount is not None
        else Decimal("0.00")
    )

    item_total = (
        quantity * unit_price
    ) - discount

    if item_total < 0:
        item_total = Decimal("0.00")

    # ---------------------------------------------------------
    # Create Sale
    # ---------------------------------------------------------

    sale = Sale.objects.create(
        shop=shop,
        customer=customer,
        invoice_number=invoice_number,
        sale_date=timezone.localdate(),
        subtotal=item_total,
        tax_amount=Decimal("0.00"),
        discount=discount,
        total_amount=item_total,
        status="confirmed",
    )

    # ---------------------------------------------------------
    # Create SaleItem
    # ---------------------------------------------------------

    SaleItem.objects.create(
        sale=sale,
        product=product,
        quantity=quantity,
        unit_price=unit_price,
        gst_rate=gst_rate,
        discount=discount,
        total=item_total,
    )

    # ---------------------------------------------------------
    # Deduct stock
    # ---------------------------------------------------------

    stock.quantity -= quantity

    stock.save(
        update_fields=[
            "quantity",
            "updated_at",
        ]
    )

    return sale