from rest_framework import serializers
from django.db import transaction
from .models import (
    Product,
    Supplier,
    Customer,
    Purchase,
    PurchaseItem,
    Stock,
    Sale,
    SaleItem,
    Invoice,
    InvoiceItem,
    Shop,
)
from .product_matcher import match_product
from decimal import Decimal, InvalidOperation

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            "id",
            "shop",
            "category",
            "name",
            "sku",
            "barcode",
            "unit",
            "purchase_price",
            "selling_price",
            "gst_rate",
            "minimum_stock",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        product = Product.objects.create(**validated_data)

        Stock.objects.get_or_create(
            shop=product.shop,
            product=product,
            defaults={
                "quantity": Decimal("0.00"),
                "reserved_quantity": Decimal("0.00"),
            },
        )

        return product
class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = [
            "id",
            "shop",
            "name",
            "phone",
            "email",
            "address",
            "gst_number",
            "created_at",
            "updated_at",
        ]
class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = [
            "id",
            "shop",
            "name",
            "phone",
            "email",
            "address",
            "gst_number",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class CustomerCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = [
            "shop",
            "name",
            "phone",
            "email",
            "address",
            "gst_number",
        ]

    def validate_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Customer name cannot be empty."
            )

        return value

    def validate_phone(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Phone number cannot be empty."
            )

        return value
class PurchaseItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseItem
        fields = [
            "id",
            "purchase",
            "product",
            "quantity",
            "unit_price",
            "gst_rate",
            "discount",
            "total",
        ]


class PurchaseSerializer(serializers.ModelSerializer):
    items = PurchaseItemSerializer(
        source="purchaseitem_set",
        many=True,
        read_only=True,
    )

    class Meta:
        model = Purchase
        fields = [
            "id",
            "shop",
            "supplier",
            "invoice_number",
            "invoice_date",
            "subtotal",
            "tax_amount",
            "discount",
            "total_amount",
            "status",
            "created_at",
            "items",
        ]
class StockSerializer(serializers.ModelSerializer):

    product_name = serializers.CharField(
        source="product.name",
        read_only=True
    )

    sku = serializers.CharField(
        source="product.sku",
        read_only=True
    )

    minimum_stock = serializers.DecimalField(
        source="product.minimum_stock",
        max_digits=12,
        decimal_places=2,
        read_only=True
    )

    available_quantity = serializers.SerializerMethodField()

    stock_status = serializers.SerializerMethodField()

    class Meta:
        model = Stock

        fields = [
            "id",
            "shop",
            "product",
            "product_name",
            "sku",
            "quantity",
            "reserved_quantity",
            "available_quantity",
            "minimum_stock",
            "stock_status",
            "updated_at",
        ]

    def get_available_quantity(self, obj):

        return obj.quantity - obj.reserved_quantity

    def get_stock_status(self, obj):

        available = (
            obj.quantity -
            obj.reserved_quantity
        )

        minimum = (
            obj.product.minimum_stock
            or Decimal("0.00")
        )

        if available <= Decimal("0.00"):
            return "out_of_stock"

        if available <= minimum:
            return "low_stock"

        return "in_stock"
    
class SaleItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SaleItem
        fields = [
            "id",
            "sale",
            "product",
            "quantity",
            "unit_price",
            "gst_rate",
            "discount",
            "total",
        ]


class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(
        source="saleitem_set",
        many=True,
        read_only=True,
    )

    class Meta:
        model = Sale
        fields = [
            "id",
            "shop",
            "customer",
            "invoice_number",
            "sale_date",
            "subtotal",
            "tax_amount",
            "discount",
            "total_amount",
            "status",
            "created_at",
            "items",
        ]

from django.db import transaction
from rest_framework import serializers

from .models import (
    Sale,
    SaleItem,
    Product,
    Stock,
    Customer,
    Shop,
)


class SaleCreateSerializer(serializers.Serializer):
    shop = serializers.PrimaryKeyRelatedField(
        queryset=Shop.objects.all()
    )

    customer = serializers.PrimaryKeyRelatedField(
        queryset=Customer.objects.all(),
        required=False,
        allow_null=True
    )

    invoice_number = serializers.CharField(max_length=50)

    sale_date = serializers.DateField()

    discount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        default=Decimal("0.00")
    )

    items = serializers.ListField(
        child=serializers.DictField(),
        allow_empty=False
    )

    def validate(self, attrs):
        shop = attrs["shop"]
        shop_id = shop.id

        customer = attrs.get("customer")
        customer_id = customer.id if customer else None

        items = attrs["items"]

        # -----------------------------------------
        # Validate customer
        # -----------------------------------------

        if customer_id is not None:

            if not Customer.objects.filter(
                id=customer_id,
                shop_id=shop_id
            ).exists():

                raise serializers.ValidationError(
                    {
                        "customer":
                        "Customer does not belong to this shop."
                    }
                )

        # -----------------------------------------
        # Validate items
        # -----------------------------------------

        if not items:

            raise serializers.ValidationError(
                {
                    "items":
                    "At least one item is required."
                }
            )

        validated_items = []
        product_ids = set()

        for index, item in enumerate(
            items,
            start=1
        ):

            # -----------------------------------------
            # Product
            # -----------------------------------------

            try:
                product_id = int(
                    item["product"]
                )

            except (
                KeyError,
                TypeError,
                ValueError
            ):

                raise serializers.ValidationError(
                    {
                        "items":
                        f"Invalid product at item {index}."
                    }
                )

            # -----------------------------------------
            # Quantity
            # -----------------------------------------

            try:
                quantity = Decimal(
                    str(item["quantity"])
                )

            except (
                TypeError,
                ValueError,
                InvalidOperation
            ):

                raise serializers.ValidationError(
                    {
                        "items":
                        f"Invalid quantity at item {index}."
                    }
                )

            if quantity <= Decimal("0"):

                raise serializers.ValidationError(
                    {
                        "items":
                        f"Quantity must be greater than 0 "
                        f"at item {index}."
                    }
                )

            # -----------------------------------------
            # Duplicate product check
            # -----------------------------------------

            if product_id in product_ids:

                raise serializers.ValidationError(
                    {
                        "items":
                        f"Product {product_id} appears "
                        f"more than once."
                    }
                )

            product_ids.add(product_id)

            # -----------------------------------------
            # Product must belong to shop
            # -----------------------------------------

            try:

                product = Product.objects.get(
                    id=product_id,
                    shop_id=shop_id
                )

            except Product.DoesNotExist:

                raise serializers.ValidationError(
                    {
                        "items":
                        f"Product {product_id} does not "
                        f"belong to this shop."
                    }
                )

            # -----------------------------------------
            # Stock record
            # -----------------------------------------

            try:

                stock = Stock.objects.get(
                    product_id=product_id,
                    shop_id=shop_id
                )

            except Stock.DoesNotExist:

                raise serializers.ValidationError(
                    {
                        "items":
                        f"No stock record exists for "
                        f"{product.name}."
                    }
                )

            # -----------------------------------------
            # NOTE:
            # Stock locking happens in create()
            # because validation runs before the
            # transaction that creates the sale.
            # -----------------------------------------

            available_stock = (
                stock.quantity
                - stock.reserved_quantity
            )

            if quantity > available_stock:

                raise serializers.ValidationError(
                    {
                        "items":
                        f"Insufficient stock for "
                        f"{product.name}. "
                        f"Available: {available_stock}, "
                        f"requested: {quantity}."
                    }
                )

            # -----------------------------------------
            # Decimal price
            # -----------------------------------------

            unit_price = (
                product.selling_price
                if product.selling_price is not None
                else Decimal("0.00")
            )

            unit_price = Decimal(
                str(unit_price)
            )

            # -----------------------------------------
            # Decimal GST
            # -----------------------------------------

            gst_rate = (
                product.gst_rate
                if product.gst_rate is not None
                else Decimal("0.00")
            )

            gst_rate = Decimal(
                str(gst_rate)
            )

            # -----------------------------------------
            # Line total
            # -----------------------------------------

            line_total = (
                quantity * unit_price
            )

            # -----------------------------------------
            # GST
            # -----------------------------------------

            line_tax = (
                line_total * gst_rate
                / Decimal("100")
            )

            validated_items.append(
                {
                    "product": product,
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "gst_rate": gst_rate,
                    "total": line_total,
                    "tax": line_tax,
                }
            )

        # -----------------------------------------
        # Calculate sale totals
        # -----------------------------------------

        subtotal = sum(
            (
                item["total"]
                for item in validated_items
            ),
            Decimal("0.00")
        )

        tax_amount = sum(
            (
                item["tax"]
                for item in validated_items
            ),
            Decimal("0.00")
        )

        discount = attrs.get(
            "discount",
            Decimal("0.00")
        )

        discount = Decimal(
            str(discount)
        )

        # -----------------------------------------
        # Discount validation
        # -----------------------------------------

        if discount < Decimal("0.00"):

            raise serializers.ValidationError(
                {
                    "discount":
                    "Discount cannot be negative."
                }
            )

        gross_total = (
            subtotal + tax_amount
        )

        if discount > gross_total:

            raise serializers.ValidationError(
                {
                    "discount":
                    "Discount cannot exceed "
                    "the sale amount."
                }
            )

        total_amount = (
            gross_total - discount
        )

        # -----------------------------------------
        # Store calculated values
        # -----------------------------------------

        attrs["validated_items"] = (
            validated_items
        )

        attrs["calculated_subtotal"] = (
            subtotal
        )

        attrs["calculated_tax"] = (
            tax_amount
        )

        attrs["calculated_total"] = (
            total_amount
        )

        return attrs

    # =================================================
    # CREATE SALE
    # =================================================

    @transaction.atomic
    def create(self, validated_data):

        validated_items = validated_data.pop(
            "validated_items"
        )

        subtotal = validated_data.pop(
            "calculated_subtotal"
        )

        tax_amount = validated_data.pop(
            "calculated_tax"
        )

        total_amount = validated_data.pop(
            "calculated_total"
        )

        discount = validated_data.get(
            "discount",
            Decimal("0.00")
        )

        shop = validated_data["shop"]

        # -----------------------------------------
        # IMPORTANT:
        # Lock all required stock rows before
        # modifying them.
        # -----------------------------------------

        product_ids = [
            item["product"].id
            for item in validated_items
        ]

        locked_stocks = (
            Stock.objects
            .select_for_update()
            .filter(
                shop=shop,
                product_id__in=product_ids
            )
        )

        stock_map = {
            stock.product_id: stock
            for stock in locked_stocks
        }

        # -----------------------------------------
        # Re-check stock AFTER obtaining locks.
        #
        # This prevents overselling when two
        # requests arrive at the same time.
        # -----------------------------------------

        for item in validated_items:

            product = item["product"]

            quantity = item["quantity"]

            stock = stock_map.get(
                product.id
            )

            if stock is None:

                raise serializers.ValidationError(
                    {
                        "items":
                        f"No stock record exists for "
                        f"{product.name}."
                    }
                )

            available_stock = (
                stock.quantity
                - stock.reserved_quantity
            )

            if quantity > available_stock:

                raise serializers.ValidationError(
                    {
                        "items":
                        f"Insufficient stock for "
                        f"{product.name}. "
                        f"Available: {available_stock}, "
                        f"requested: {quantity}."
                    }
                )

        # -----------------------------------------
        # Create Sale
        # -----------------------------------------

        sale = Sale.objects.create(
            shop=validated_data["shop"],
            customer=validated_data.get(
                "customer"
            ),
            invoice_number=validated_data[
                "invoice_number"
            ],
            sale_date=validated_data[
                "sale_date"
            ],
            subtotal=subtotal,
            tax_amount=tax_amount,
            discount=discount,
            total_amount=total_amount,
            status="confirmed",
        )

        # -----------------------------------------
        # Create SaleItems + reduce stock
        # -----------------------------------------

        for item in validated_items:

            product = item["product"]

            quantity = item["quantity"]

            unit_price = item["unit_price"]

            gst_rate = item["gst_rate"]

            line_total = item["total"]

            # -------------------------------------
            # Create SaleItem
            # -------------------------------------

            SaleItem.objects.create(
                sale=sale,
                product=product,
                quantity=quantity,
                unit_price=unit_price,
                gst_rate=gst_rate,
                discount=Decimal("0.00"),
                total=line_total,
            )

            # -------------------------------------
            # Reduce stock
            # -------------------------------------

            stock = stock_map[
                product.id
            ]

            stock.quantity = (
                stock.quantity - quantity
            )

            stock.save(
                update_fields=[
                    "quantity",
                    "updated_at",
                ]
            )

        return sale


class AIConfirmSaleSerializer(serializers.Serializer):
    shop = serializers.PrimaryKeyRelatedField(
        queryset=Shop.objects.all()
    )

    customer = serializers.PrimaryKeyRelatedField(
        queryset=Customer.objects.all(),
        required=False,
        allow_null=True
    )

    command = serializers.CharField()

    invoice_number = serializers.CharField(
        max_length=50
    )

    sale_date = serializers.DateField()

    discount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        default=Decimal("0.00")
    )

    def validate_command(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Sales command cannot be empty."
            )

        return value

class PurchaseCreateSerializer(serializers.Serializer):
    shop = serializers.PrimaryKeyRelatedField(
        queryset=Shop.objects.all()
    )

    supplier = serializers.PrimaryKeyRelatedField(
        queryset=Supplier.objects.all()
    )

    invoice_number = serializers.CharField(max_length=100)

    invoice_date = serializers.DateField()

    discount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        default=0
    )

    items = serializers.ListField(
        child=serializers.DictField(),
        allow_empty=False
    )

    def validate(self, attrs):
        shop = attrs["shop"]
        shop_id = shop.id

        supplier = attrs["supplier"]
        supplier_id = supplier.id

        items = attrs["items"]

        # -----------------------------------------
        # Validate supplier belongs to this shop
        # -----------------------------------------
        if not Supplier.objects.filter(
            id=supplier_id,
            shop_id=shop_id
        ).exists():
            raise serializers.ValidationError(
                {
                    "supplier":
                    "Supplier does not belong to this shop."
                }
            )

        # -----------------------------------------
        # Validate invoice number
        # -----------------------------------------
        if Purchase.objects.filter(
            shop_id=shop_id,
            invoice_number=attrs["invoice_number"]
        ).exists():
            raise serializers.ValidationError(
                {
                    "invoice_number":
                    "This invoice number already exists for this shop."
                }
            )

        if not items:
            raise serializers.ValidationError(
                {
                    "items":
                    "At least one item is required."
                }
            )

        validated_items = []
        product_ids = set()

        # -----------------------------------------
        # Validate purchase items
        # -----------------------------------------
        for index, item in enumerate(items, start=1):

            try:
                product_id = int(item["product"])
                quantity = Decimal(str(item["quantity"]))
                unit_price = Decimal(str(item["unit_price"]))

            except (KeyError, TypeError, ValueError):
                raise serializers.ValidationError(
                    {
                        "items":
                        f"Invalid product, quantity or unit_price "
                        f"at item {index}."
                    }
                )

            if quantity <= 0:
                raise serializers.ValidationError(
                    {
                        "items":
                        f"Quantity must be greater than 0 "
                        f"at item {index}."
                    }
                )

            if unit_price < 0:
                raise serializers.ValidationError(
                    {
                        "items":
                        f"Unit price cannot be negative "
                        f"at item {index}."
                    }
                )

            # Prevent duplicate product lines
            if product_id in product_ids:
                raise serializers.ValidationError(
                    {
                        "items":
                        f"Product {product_id} appears more than once."
                    }
                )

            product_ids.add(product_id)

            # -----------------------------------------
            # Product must belong to the shop
            # -----------------------------------------
            try:
                product = Product.objects.get(
                    id=product_id,
                    shop_id=shop_id
                )

            except Product.DoesNotExist:
                raise serializers.ValidationError(
                    {
                        "items":
                        f"Product {product_id} does not belong "
                        f"to this shop."
                    }
                )

            # -----------------------------------------
            # GST
            # -----------------------------------------
            gst_rate = Decimal(str(product.gst_rate or 0))

            line_total = quantity * unit_price

            line_tax = line_total * gst_rate / Decimal("100")

            validated_items.append(
                {
                    "product": product,
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "gst_rate": gst_rate,
                    "total": line_total,
                    "tax": line_tax,
                }
            )

        # -----------------------------------------
        # Calculate totals
        # -----------------------------------------
        subtotal = sum(
            (item["total"] for item in validated_items),
            Decimal("0.00")
            )

        tax_amount = sum(
            (item["tax"] for item in validated_items),
            Decimal("0.00")
            )
        discount = Decimal(
            str(attrs.get("discount") or 0)
        )

        if discount < 0:
            raise serializers.ValidationError(
                {
                    "discount":
                    "Discount cannot be negative."
                }
            )

        if discount > subtotal + tax_amount:
            raise serializers.ValidationError(
                {
                    "discount":
                    "Discount cannot exceed the purchase amount."
                }
            )

        total_amount = (
            subtotal +
            tax_amount -
            discount
        )

        attrs["validated_items"] = validated_items
        attrs["calculated_subtotal"] = subtotal
        attrs["calculated_tax"] = tax_amount
        attrs["calculated_total"] = total_amount

        return attrs

    @transaction.atomic
    def create(self, validated_data):

        validated_items = validated_data.pop(
            "validated_items"
        )

        subtotal = validated_data.pop(
            "calculated_subtotal"
        )

        tax_amount = validated_data.pop(
            "calculated_tax"
        )

        total_amount = validated_data.pop(
            "calculated_total"
        )

        discount = validated_data.get(
            "discount",
            0
        )

        # -----------------------------------------
        # Create purchase
        # -----------------------------------------
        purchase = Purchase.objects.create(
            shop=validated_data["shop"],
            supplier=validated_data["supplier"],
            invoice_number=validated_data["invoice_number"],
            invoice_date=validated_data["invoice_date"],
            subtotal=subtotal,
            tax_amount=tax_amount,
            discount=discount,
            total_amount=total_amount,
            status="confirmed",
        )

        # -----------------------------------------
        # Create items + increase stock
        # -----------------------------------------
        for item in validated_items:

            PurchaseItem.objects.create(
                purchase=purchase,
                product=item["product"],
                quantity=item["quantity"],
                unit_price=item["unit_price"],
                gst_rate=item["gst_rate"],
                discount=0,
                total=item["total"],
            )

            # Get existing stock record
            stock, created = Stock.objects.get_or_create(
                shop_id=validated_data["shop"].id,
                product_id=item["product"].id,
                defaults={
                    "quantity": Decimal("0.00"),
                "reserved_quantity": Decimal("0.00"),
                },
            )

            # Increase stock
            stock.quantity = (
             stock.quantity + Decimal(str(item["quantity"]))
            )

            stock.save(
            update_fields=["quantity"]
            )
        return purchase


# ============================================================
# INVOICE OCR UPLOAD
# ============================================================

class InvoiceUploadSerializer(serializers.Serializer):

    shop = serializers.PrimaryKeyRelatedField(
        queryset=Shop.objects.all()
    )

    file = serializers.ImageField()

    def create(self, validated_data):
        import os
        import uuid

        from decimal import Decimal
        from datetime import datetime

        from django.core.files.storage import default_storage
        from django.utils import timezone

        from .ocr_parser import extract_invoice_data

        shop = validated_data["shop"]
        uploaded_file = validated_data["file"]

        # ----------------------------------------------------
        # 1. Save uploaded file
        # ----------------------------------------------------

        original_name = os.path.basename(
            uploaded_file.name
        )

        extension = os.path.splitext(
            original_name
        )[1].lower()

        unique_name = (
            f"{uuid.uuid4().hex}{extension}"
        )

        file_path = os.path.join(
            "invoices",
            unique_name
        )

        saved_path = default_storage.save(
            file_path,
            uploaded_file
        )

        # ----------------------------------------------------
        # 2. Create Invoice record
        # ----------------------------------------------------

        invoice = Invoice.objects.create(
            shop=shop,
            file_name=original_name,
            file_path=saved_path,
            status="uploaded",
            uploaded_at=timezone.now(),
        )

        try:

            # ------------------------------------------------
            # 3. Get physical file path
            # ------------------------------------------------

            full_path = default_storage.path(
                saved_path
            )

            # ------------------------------------------------
            # 4. Run OCR + parser
            # ------------------------------------------------

            invoice_data = extract_invoice_data(
                full_path
            )

            # ------------------------------------------------
            # 5. Invoice number
            # ------------------------------------------------

            invoice_number = invoice_data.get(
                "invoice_number"
            )

            if invoice_number:
                invoice.invoice_number = str(
                    invoice_number
                ).strip()

            # ------------------------------------------------
            # 6. Invoice date
            # ------------------------------------------------

            invoice_date = invoice_data.get(
                "invoice_date"
            )

            if invoice_date:

                if isinstance(
                    invoice_date,
                    str
                ):
                    parsed_date = None

                    # Try DD/MM/YYYY
                    for date_format in (
                        "%d/%m/%Y",
                        "%d-%m-%Y",
                        "%d.%m.%Y",
                    ):
                        try:
                            parsed_date = datetime.strptime(
                                invoice_date,
                                date_format
                            ).date()
                            break
                        except ValueError:
                            pass

                    # Try YYYY-MM-DD
                    if parsed_date is None:
                        try:
                            parsed_date = datetime.strptime(
                                invoice_date,
                                "%Y-%m-%d"
                            ).date()
                        except ValueError:
                            pass

                    invoice.invoice_date = parsed_date

                else:
                    invoice.invoice_date = invoice_date

            # ------------------------------------------------
            # 7. Save processed invoice fields
            # ------------------------------------------------

            invoice.status = "processed"

            invoice.processed_at = timezone.now()

            invoice.save(
                update_fields=[
                    "invoice_number",
                    "invoice_date",
                    "status",
                    "processed_at",
                    "uploaded_at",
                ]
            )

            # ------------------------------------------------
            # 8. Create InvoiceItem records
            # ------------------------------------------------

            items = invoice_data.get(
                "items",
                []
            )

            for item in items:

                description = (
                    item.get("description")
                    or ""
                ).strip()

                if not description:
                    continue

                quantity = item.get(
                    "quantity",
                    Decimal("1")
                )

                unit_price = item.get(
                    "unit_price"
                )

                amount = item.get(
                    "amount"
                )

                # ------------------------------------------------
                # Safety conversion
                # ------------------------------------------------

                try:
                    quantity = Decimal(
                        str(quantity)
                    )
                except Exception:
                    quantity = Decimal("1")

                try:
                    unit_price = Decimal(
                        str(unit_price)
                    ) if unit_price is not None else None
                except Exception:
                    unit_price = None

                try:
                    amount = Decimal(
                        str(amount)
                    ) if amount is not None else None
                except Exception:
                    amount = None

                # ------------------------------------------------
                # IMPORTANT
                #
                # If parser says:
                #
                # description = 500 Lb Anvil
                # quantity = 1
                # unit_price = 4520.00
                # amount = 4520.00
                #
                # we preserve exactly that.
                # ------------------------------------------------

                if unit_price is None and amount is not None:

                    if quantity > 0:
                        unit_price = (
                            amount / quantity
                        )
                    else:
                        unit_price = amount

                if unit_price is None:
                    unit_price = Decimal("0.00")

                # ------------------------------------------------
                # PRODUCT MATCHING
                # ------------------------------------------------

                matched_product = match_product(
                shop=shop,
                extracted_name=description,
                )

                matched = matched_product is not None


                # ------------------------------------------------
                # CREATE INVOICE ITEM
                # ------------------------------------------------

                InvoiceItem.objects.create(
                    invoice=invoice,
                    product=matched_product,
                    extracted_name=description,
                    quantity=quantity,
                    unit_price=unit_price,
                    gst_rate=item.get("gst_rate"),
                    confidence_score=item.get("confidence_score"),
                    matched=matched,
                    )

            # ------------------------------------------------
            # UPDATE STOCK
            #
            # ONLY when product was successfully matched.
            # ------------------------------------------------
            if matched_product is not None:

                stock, created = Stock.objects.get_or_create(
                shop=shop,
                product=matched_product,
                defaults={
                "quantity": Decimal("0.00"),
                "reserved_quantity": Decimal("0.00"),
                    },
                )

                stock.quantity = (
                stock.quantity + quantity
                )

                stock.save(
                    update_fields=["quantity","updated_at",]
                )

            # ------------------------------------------------
            # 9. Return invoice
            # ------------------------------------------------

            return invoice

        except Exception as exc:

            # ------------------------------------------------
            # OCR failed
            #
            # Keep uploaded invoice in database but mark
            # processing as failed.
            # ------------------------------------------------

            invoice.status = "ocr_failed"

            invoice.processed_at = timezone.now()

            invoice.save(
                update_fields=[
                    "status",
                    "processed_at",
                ]
            )

            # Show actual OCR error to Django/Postman
            raise exc


# ============================================================
# INVOICE RESPONSE SERIALIZER
# ============================================================

class InvoiceItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(
        source="product.name",
        read_only=True
    )

    class Meta:
        model = SaleItem
        fields = [
            "id",
            "product",
            "product_name",
            "quantity",
            "unit_price",
            "gst_rate",
            "discount",
            "total",
        ]


class InvoiceSerializer(serializers.ModelSerializer):
    shop_name = serializers.CharField(
        source="shop.shop_name",
        read_only=True
    )
    shop_phone = serializers.CharField(
        source="shop.phone",
        read_only=True
    )
    shop_email = serializers.CharField(
        source="shop.email",
        read_only=True
    )
    shop_address = serializers.CharField(
        source="shop.address",
        read_only=True
    )
    shop_city = serializers.CharField(
        source="shop.city",
        read_only=True
    )
    shop_state = serializers.CharField(
        source="shop.state",
        read_only=True
    )
    shop_gst_number = serializers.CharField(
        source="shop.gst_number",
        read_only=True
    )

    customer_name = serializers.CharField(
        source="customer.name",
        read_only=True,
        allow_null=True
    )
    customer_phone = serializers.CharField(
        source="customer.phone",
        read_only=True,
        allow_null=True
    )
    customer_email = serializers.CharField(
        source="customer.email",
        read_only=True,
        allow_null=True
    )
    customer_address = serializers.CharField(
        source="customer.address",
        read_only=True,
        allow_null=True
    )
    customer_gst_number = serializers.CharField(
        source="customer.gst_number",
        read_only=True,
        allow_null=True
    )

    items = InvoiceItemSerializer(
        source="saleitem_set",
        many=True,
        read_only=True
    )

    class Meta:
        model = Sale
        fields = [
            "id",
            "invoice_number",
            "sale_date",
            "status",

            "shop_name",
            "shop_phone",
            "shop_email",
            "shop_address",
            "shop_city",
            "shop_state",
            "shop_gst_number",

            "customer_name",
            "customer_phone",
            "customer_email",
            "customer_address",
            "customer_gst_number",

            "items",

            "subtotal",
            "tax_amount",
            "discount",
            "total_amount",
        ]
class AISalesCommandSerializer(serializers.Serializer):
    shop = serializers.PrimaryKeyRelatedField(queryset=Shop.objects.all())
    command = serializers.CharField()

    def validate_command(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Sales command cannot be empty."
            )

        return value
class AISalesPreviewSerializer(serializers.Serializer):
    shop = serializers.PrimaryKeyRelatedField(
        queryset=Shop.objects.all()
    )
    command = serializers.CharField()

    def validate_command(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Sales command cannot be empty."
            )

        return value
class AISalesChatSerializer(serializers.Serializer):
    shop = serializers.PrimaryKeyRelatedField(
        queryset=Shop.objects.all()
    )

    message = serializers.CharField()

    def validate_message(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Message cannot be empty."
            )

        return value