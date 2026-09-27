from decimal import Decimal
from .models import Product, Stock
from .ai_sales_parser import parse_sales_command


def build_sales_preview(shop_id, command):
    parsed = parse_sales_command(shop_id, command)

    items = []
    subtotal = Decimal("0.00")
    tax_amount = Decimal("0.00")

    for parsed_item in parsed["items"]:
        product = Product.objects.get(
            id=parsed_item["product_id"],
            shop_id=shop_id,
        )

        stock = Stock.objects.filter(
            shop_id=shop_id,
            product_id=product.id,
        ).first()

        if stock is None:
            raise ValueError(
                f"No stock record exists for {product.name}."
            )

        quantity = Decimal(str(parsed_item["quantity"]))

        available_stock = (
            stock.quantity - stock.reserved_quantity
        )

        if quantity > available_stock:
            raise ValueError(
                f"Insufficient stock for {product.name}. "
                f"Available: {available_stock}, "
                f"requested: {quantity}."
            )

        unit_price = (
            Decimal(str(product.selling_price))
            if product.selling_price is not None
            else Decimal("0.00")
        )

        gst_rate = (
            Decimal(str(product.gst_rate))
            if product.gst_rate is not None
            else Decimal("0.00")
        )

        amount = quantity * unit_price

        tax = amount * gst_rate / Decimal("100")

        subtotal += amount
        tax_amount += tax

        items.append({
            "product_id": product.id,
            "product_name": product.name,
            "quantity": quantity,
            "available_stock": available_stock,
            "unit_price": unit_price,
            "gst_rate": gst_rate,
            "amount": amount,
            "tax": tax,
        })

    total_amount = subtotal + tax_amount

    return {
        "customer_id": parsed["customer_id"],
        "customer_name": parsed["customer_name"],
        "items": items,
        "subtotal": subtotal,
        "tax_amount": tax_amount,
        "discount": Decimal("0.00"),
        "total_amount": total_amount,
    }