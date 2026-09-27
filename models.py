from django.db import models


class User(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    email = models.CharField(max_length=150, unique=True)
    password = models.CharField(max_length=255)
    phone = models.CharField(max_length=15, blank=True, null=True)
    role = models.CharField(max_length=20, default="owner")
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = "users"

    def __str__(self):
        return self.name


class Shop(models.Model):
    id = models.AutoField(primary_key=True)
    shop_name = models.CharField(max_length=150)
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        db_column="owner_id",
    )
    phone = models.CharField(max_length=15, blank=True, null=True)
    email = models.CharField(max_length=150, blank=True, null=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    state = models.CharField(max_length=100, blank=True, null=True)
    gst_number = models.CharField(max_length=20, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = "shops"

    def __str__(self):
        return self.shop_name


class Category(models.Model):
    id = models.AutoField(primary_key=True)
    shop = models.ForeignKey(
        Shop,
        on_delete=models.CASCADE,
        db_column="shop_id",
    )
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = "categories"

    def __str__(self):
        return self.name


class Supplier(models.Model):
    id = models.AutoField(primary_key=True)
    shop = models.ForeignKey(
        Shop,
        on_delete=models.CASCADE,
        db_column="shop_id",
    )
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15, blank=True, null=True)
    email = models.CharField(max_length=100, blank=True, null=True)
    address = models.CharField(max_length=150, blank=True, null=True)
    gst_number = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = "suppliers"

    def __str__(self):
        return self.name


class Customer(models.Model):
    id = models.AutoField(primary_key=True)
    shop = models.ForeignKey(
        Shop,
        on_delete=models.CASCADE,
        db_column="shop_id",
    )
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15, blank=True, null=True)
    email = models.CharField(max_length=100, blank=True, null=True)
    address = models.CharField(max_length=150, blank=True, null=True)
    gst_number = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = "customers"

    def __str__(self):
        return self.name


class Product(models.Model):
    id = models.AutoField(primary_key=True)

    shop = models.ForeignKey(
        Shop,
        on_delete=models.CASCADE,
        db_column="shop_id",
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.RESTRICT,
        db_column="category_id",
    )

    name = models.CharField(max_length=150)
    sku = models.CharField(max_length=50, blank=True, null=True)
    barcode = models.CharField(max_length=100, blank=True, null=True)
    unit = models.CharField(max_length=20)

    purchase_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    selling_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    gst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
    )

    minimum_stock = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    created_at = models.DateTimeField(blank=True, null=True)
    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = "products"
        unique_together = (
            ("shop", "sku"),
            ("shop", "barcode"),
        )

    def __str__(self):
        return self.name


class Purchase(models.Model):
    id = models.AutoField(primary_key=True)

    shop = models.ForeignKey(
        Shop,
        on_delete=models.CASCADE,
        db_column="shop_id",
    )

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.RESTRICT,
        db_column="supplier_id",
    )

    invoice_number = models.CharField(max_length=100)
    invoice_date = models.DateField()

    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    tax_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    discount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    status = models.CharField(
        max_length=20,
        default="confirmed",
    )

    created_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = "purchases"
        unique_together = (
            ("shop", "invoice_number"),
        )

    def __str__(self):
        return self.invoice_number


class PurchaseItem(models.Model):
    id = models.AutoField(primary_key=True)

    purchase = models.ForeignKey(
        Purchase,
        on_delete=models.CASCADE,
        db_column="purchase_id",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.RESTRICT,
        db_column="product_id",
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    gst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
    )

    discount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    class Meta:
        managed = False
        db_table = "purchase_items"

    def __str__(self):
        return f"{self.purchase.invoice_number} - {self.product.name}"


class Sale(models.Model):
    id = models.AutoField(primary_key=True)

    shop = models.ForeignKey(
        Shop,
        on_delete=models.CASCADE,
        db_column="shop_id",
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        db_column="customer_id",
        blank=True,
        null=True,
    )

    invoice_number = models.CharField(max_length=50)
    sale_date = models.DateField()

    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    tax_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    discount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    status = models.CharField(
        max_length=20,
        default="confirmed",
    )

    created_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = "sales"
        unique_together = (
            ("shop", "invoice_number"),
        )

    def __str__(self):
        return self.invoice_number


class SaleItem(models.Model):
    id = models.AutoField(primary_key=True)

    sale = models.ForeignKey(
        Sale,
        on_delete=models.CASCADE,
        db_column="sale_id",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.RESTRICT,
        db_column="product_id",
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    gst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
    )

    discount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
    )

    total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    class Meta:
        managed = False
        db_table = "sale_items"

    def __str__(self):
        return f"{self.sale.invoice_number} - {self.product.name}"


class Stock(models.Model):
    id = models.AutoField(primary_key=True)

    shop = models.ForeignKey(
        Shop,
        on_delete=models.CASCADE,
        db_column="shop_id",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.RESTRICT,
        db_column="product_id",
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    reserved_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    updated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = "stock"
        unique_together = (
            ("shop", "product"),
        )

    def __str__(self):
        return f"{self.product.name} - {self.quantity}"


class Invoice(models.Model):
    id = models.AutoField(primary_key=True)

    shop = models.ForeignKey(
        Shop,
        on_delete=models.CASCADE,
        db_column="shop_id",
    )

    # The existing MySQL column is "suplier_id".
    # We intentionally keep the database unchanged.
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.SET_NULL,
        db_column="suplier_id",
        blank=True,
        null=True,
    )

    file_name = models.CharField(max_length=255)
    file_path = models.CharField(max_length=500)

    invoice_number = models.CharField(
        max_length=50,
        blank=True,
        null=True,
    )

    invoice_date = models.DateField(
        blank=True,
        null=True,
    )

    status = models.CharField(
        max_length=30,
        default="uploaded",
    )

    uploaded_at = models.DateTimeField(
        blank=True,
        null=True,
    )

    processed_at = models.DateTimeField(
        blank=True,
        null=True,
    )

    class Meta:
        managed = False
        db_table = "invoices"

    def __str__(self):
        return self.invoice_number or self.file_name


class InvoiceItem(models.Model):
    id = models.AutoField(primary_key=True)

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        db_column="invoice_id",
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        db_column="product_id",
        blank=True,
        null=True,
    )

    extracted_name = models.CharField(max_length=150)

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    gst_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
    )

    confidence_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        blank=True,
        null=True,
    )

    matched = models.BooleanField(default=False)

    class Meta:
        managed = False
        db_table = "invoice_items"

    def __str__(self):
        return self.extracted_name


class Payment(models.Model):
    id = models.AutoField(primary_key=True)

    shop = models.ForeignKey(
        Shop,
        on_delete=models.CASCADE,
        db_column="shop_id",
    )

    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.SET_NULL,
        db_column="supplier_id",
        blank=True,
        null=True,
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        db_column="customer_id",
        blank=True,
        null=True,
    )

    purchase = models.ForeignKey(
        Purchase,
        on_delete=models.SET_NULL,
        db_column="purchase_id",
        blank=True,
        null=True,
    )

    sale = models.ForeignKey(
        Sale,
        on_delete=models.SET_NULL,
        db_column="sale_id",
        blank=True,
        null=True,
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    payment_type = models.CharField(max_length=20)
    payment_method = models.CharField(max_length=30)
    payment_date = models.DateField()

    notes = models.CharField(
        max_length=255,
        blank=True,
        null=True,
    )

    created_at = models.DateTimeField(
        blank=True,
        null=True,
    )

    class Meta:
        managed = False
        db_table = "payments"

    def __str__(self):
        return f"{self.payment_type} - {self.amount}"


class AIConversation(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("confirmed", "Confirmed"),
        ("cancelled", "Cancelled"),
        ("expired", "Expired"),
    ]

    id = models.AutoField(primary_key=True)

    shop = models.ForeignKey(
        Shop,
        on_delete=models.CASCADE,
        db_column="shop_id",
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        db_column="customer_id",
        blank=True,
        null=True,
    )

    command = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
    )

    preview_data = models.JSONField()

    invoice_number = models.CharField(
        max_length=50,
        blank=True,
        null=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    expires_at = models.DateTimeField(
        blank=True,
        null=True,
    )

    class Meta:
        db_table = "ai_conversations"