from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from datetime import timedelta

from .models import AIConversation
from .ai_sales_parser import parse_sales_command
from .ai_sales_preview import build_sales_preview
from .serializers import SaleCreateSerializer, InvoiceSerializer


def create_sales_chat_response(shop_id, message):
    if not message or not message.strip():
        raise ValueError("Message cannot be empty.")

    message = message.strip()

    # Parse command
    parsed = parse_sales_command(
        shop_id=shop_id,
        command=message,
    )

    # Build sale preview
    preview = build_sales_preview(
        shop_id=shop_id,
        command=message,
    )

    # Build human-readable response
    lines = []

    lines.append(
        f"Customer: {preview['customer_name']}"
    )

    lines.append("")

    for item in preview["items"]:
        quantity = item["quantity"]
        product_name = item["product_name"]
        amount = item["amount"]

        lines.append(
            f"{product_name} × {quantity} = ₹{amount:.2f}"
        )

    lines.append("")

    lines.append(
        f"Subtotal: ₹{preview['subtotal']:.2f}"
    )

    lines.append(
        f"GST: ₹{preview['tax_amount']:.2f}"
    )

    lines.append(
        f"Discount: ₹{preview['discount']:.2f}"
    )

    lines.append(
        f"Total: ₹{preview['total_amount']:.2f}"
    )

    lines.append("")

    lines.append(
        "Please confirm the sale."
    )

    # Store preview safely in JSON
    preview_data = {
        "customer_id": preview["customer_id"],
        "customer_name": preview["customer_name"],
        "items": [],
        "subtotal": str(preview["subtotal"]),
        "tax_amount": str(preview["tax_amount"]),
        "discount": str(preview["discount"]),
        "total_amount": str(preview["total_amount"]),
    }

    for item in preview["items"]:
        preview_data["items"].append({
            "product_id": item["product_id"],
            "product_name": item["product_name"],
            "quantity": str(item["quantity"]),
            "available_stock": str(
                item["available_stock"]
            ),
            "unit_price": str(
                item["unit_price"]
            ),
            "gst_rate": str(
                item["gst_rate"]
            ),
            "amount": str(
                item["amount"]
            ),
            "tax": str(
                item["tax"]
            ),
        })

    # Create pending AI conversation
    conversation = AIConversation.objects.create(
        shop_id=shop_id,
        customer_id=parsed["customer_id"],
        command=message,
        status="pending",
        preview_data=preview_data,
        expires_at=(
            timezone.now() +
            timedelta(minutes=10)
        ),
    )

    return {
        "conversation_id": conversation.id,
        "type": "sale_confirmation",
        "message": "\n".join(lines),
        "customer_id": parsed["customer_id"],
        "customer_name": parsed["customer_name"],
        "preview": preview,
    }


def confirm_pending_sale(shop_id):
    with transaction.atomic():

        conversation = (
            AIConversation.objects
            .select_for_update()
            .filter(
                shop_id=shop_id,
                status="pending",
            )
            .order_by("-created_at")
            .first()
        )

        if conversation is None:
            raise ValueError(
                "No pending sale found."
            )

        # Check expiry
        if (
            conversation.expires_at
            and conversation.expires_at < timezone.now()
        ):
            conversation.status = "expired"

            conversation.save(
                update_fields=["status"]
            )

            raise ValueError(
                "The pending sale has expired."
            )

        preview = conversation.preview_data

        # Rebuild items for SaleCreateSerializer
        items = []

        for item in preview["items"]:
            items.append({
                "product": item["product_id"],
                "quantity": item["quantity"],
            })

        # Generate invoice number
        invoice_number = (
            f"AI-{timezone.now().strftime('%Y%m%d%H%M%S')}"
            f"-{conversation.id}"
        )

        sale_data = {
            "shop": shop_id,
            "customer": conversation.customer_id,
            "invoice_number": invoice_number,
            "sale_date": timezone.localdate(),
            "discount": Decimal(
                preview.get(
                    "discount",
                    "0.00"
                )
            ),
            "items": items,
        }

        # Use existing authoritative sale logic
        sale_serializer = SaleCreateSerializer(
            data=sale_data
        )

        sale_serializer.is_valid(
            raise_exception=True
        )

        sale = sale_serializer.save()

        # Mark conversation confirmed
        conversation.status = "confirmed"
        conversation.invoice_number = invoice_number

        conversation.save(
            update_fields=[
                "status",
                "invoice_number",
            ]
        )

    invoice = InvoiceSerializer(sale).data

    return {
        "conversation_id": conversation.id,
        "type": "sale_confirmed",
        "message": (
            "Sale confirmed successfully.\n"
            f"Invoice: {invoice_number}\n"
            f"Customer: {conversation.customer_id}\n"
            f"Total: ₹{invoice['total_amount']}"
        ),
        "invoice": invoice,
    }


def cancel_pending_sale(shop_id):
    with transaction.atomic():

        conversation = (
            AIConversation.objects
            .select_for_update()
            .filter(
                shop_id=shop_id,
                status="pending",
            )
            .order_by("-created_at")
            .first()
        )

        if conversation is None:
            raise ValueError(
                "No pending sale found."
            )

        conversation.status = "cancelled"

        conversation.save(
            update_fields=["status"]
        )

    return {
        "conversation_id": conversation.id,
        "type": "sale_cancelled",
        "message": (
            "The pending sale has been cancelled. "
            "No stock was changed."
        ),
    }