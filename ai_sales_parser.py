import re
from decimal import Decimal

from .models import Customer, Product


def parse_sales_command(shop_id, command):
    """
    Convert a simple natural-language sales command
    into structured customer + product information.

    Example:
    Rahul Kumar ko 2 Coca Cola aur 1 Pepsi sell karo.
    """

    if not command or not command.strip():
        raise ValueError("Sales command cannot be empty.")

    command = command.strip()

    # -------------------------------------------------
    # 1. Find customer
    # -------------------------------------------------

    customers = Customer.objects.filter(shop_id=shop_id)

    matched_customer = None

    for customer in customers:
        if customer.name.lower() in command.lower():
            matched_customer = customer
            break

    if matched_customer is None:
        raise ValueError(
            "Customer could not be identified from the command."
        )

    # -------------------------------------------------
    # 2. Find products and quantities
    # -------------------------------------------------

    products = Product.objects.filter(shop_id=shop_id)

    matched_items = []

    for product in products:

        product_name = product.name.strip()

        if product_name.lower() not in command.lower():
            continue

        # Look for quantity immediately before the product name.
        pattern = rf"(\d+(?:\.\d+)?)\s*{re.escape(product_name)}"

        match = re.search(
            pattern,
            command,
            re.IGNORECASE
        )

        if not match:
            continue

        quantity = Decimal(match.group(1))

        if quantity <= Decimal("0"):
            raise ValueError(
                f"Invalid quantity for {product_name}."
            )

        matched_items.append(
            {
                "product_id": product.id,
                "product_name": product.name,
                "quantity": quantity,
            }
        )

    if not matched_items:
        raise ValueError(
            "No products could be identified from the command."
        )

    return {
        "customer_id": matched_customer.id,
        "customer_name": matched_customer.name,
        "items": matched_items,
    }