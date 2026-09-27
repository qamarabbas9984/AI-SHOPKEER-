
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.response import Response
from rest_framework import status
from rest_framework.views import APIView

from .ai_sales_parser import parse_sales_command
from .ai_sales_preview import build_sales_preview
from .ai_sales_chat import (
    create_sales_chat_response,
    confirm_pending_sale,
    cancel_pending_sale,
)

from .models import (
    Product,
    Supplier,
    Customer,
    Purchase,
    Stock,
    Sale,
    Invoice,
    SaleItem,
)

from .serializers import (
    ProductSerializer,
    SupplierSerializer,
    CustomerSerializer,
    PurchaseSerializer,
    PurchaseCreateSerializer,
    StockSerializer,
    SaleSerializer,
    SaleCreateSerializer,
    CustomerCreateSerializer,
    CustomerSerializer,
    InvoiceSerializer,
    AISalesCommandSerializer,
    AISalesPreviewSerializer,
    AIConfirmSaleSerializer,
    AISalesChatSerializer,
    
)
from .serializers import InvoiceUploadSerializer, InvoiceSerializer
from django.shortcuts import render
from decimal import Decimal
from django.db.models import Sum, Count, F, ExpressionWrapper, DecimalField
from django.utils import timezone

class InvoiceUploadAPIView(generics.CreateAPIView):
    serializer_class = InvoiceUploadSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        invoice = serializer.save()

        response_serializer = InvoiceSerializer(invoice)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )

    
class SaleCreateAPIView(generics.CreateAPIView):
    serializer_class = SaleCreateSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        sale = serializer.save()

        response_serializer = SaleSerializer(sale)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )
class ProductListCreateAPIView(generics.ListCreateAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class ProductDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class SupplierListCreateAPIView(generics.ListCreateAPIView):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer


class SupplierDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer


class CustomerListCreateAPIView(generics.ListCreateAPIView):
    queryset = Customer.objects.all()

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CustomerCreateSerializer
        return CustomerSerializer



class CustomerDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer


class PurchaseListAPIView(generics.ListAPIView):
    queryset = Purchase.objects.all()
    serializer_class = PurchaseSerializer


class PurchaseDetailAPIView(generics.RetrieveAPIView):
    queryset = Purchase.objects.all()
    serializer_class = PurchaseSerializer

class PurchaseCreateAPIView(generics.CreateAPIView):
    serializer_class = PurchaseCreateSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        purchase = serializer.save()

        response_serializer = PurchaseSerializer(purchase)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )

class StockListAPIView(generics.ListAPIView):
    serializer_class = StockSerializer

    def get_queryset(self):
        queryset = Stock.objects.select_related("product").all()

        shop_id = self.request.query_params.get("shop")

        if shop_id:
            queryset = queryset.filter(shop_id=shop_id)

        return queryset


class StockDetailAPIView(generics.RetrieveAPIView):
    queryset = Stock.objects.all()
    serializer_class = StockSerializer

class LowStockAPIView(generics.ListAPIView):
    serializer_class = StockSerializer

    def get_queryset(self):
        shop_id = self.request.query_params.get("shop")

        queryset = Stock.objects.select_related("product").annotate(
            available_qty=ExpressionWrapper(
                F("quantity") - F("reserved_quantity"),
                output_field=DecimalField(
                    max_digits=12,
                    decimal_places=2
                )
            )
        )

        if shop_id:
            queryset = queryset.filter(shop_id=shop_id)

        return queryset.filter(
            available_qty__lte=F("product__minimum_stock")
        )

class SaleListAPIView(generics.ListAPIView):
    queryset = Sale.objects.all()
    serializer_class = SaleSerializer


class SaleDetailAPIView(generics.RetrieveAPIView):
    queryset = Sale.objects.all()
    serializer_class = SaleSerializer

class InvoiceDetailAPIView(generics.RetrieveAPIView):
    queryset = Sale.objects.select_related(
        "shop",
        "customer",
    ).prefetch_related(
        "saleitem_set__product"
    )
    serializer_class = InvoiceSerializer

class InvoicePrintAPIView(generics.RetrieveAPIView):
    queryset = Sale.objects.select_related(
        "shop",
        "customer",
    ).prefetch_related(
        "saleitem_set__product"
    )

    def get(self, request, *args, **kwargs):
        sale = self.get_object()

        return render(
            request,
            "shop/invoice.html",
            {
                "sale": sale,
            },
        )
class AISalesCommandParseAPIView(APIView):

    def post(self, request):
        serializer = AISalesCommandSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        shop = serializer.validated_data["shop"]
        command = serializer.validated_data["command"]

        try:
            result = parse_sales_command(
                shop.id,
                command
            )

        except ValueError as e:
            return Response(
                {
                    "success": False,
                    "error": str(e)
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {
                "success": True,
                "data": result
            },
            status=status.HTTP_200_OK
        )
class AISalesPreviewAPIView(APIView):

    def post(self, request):
        serializer = AISalesPreviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        shop = serializer.validated_data["shop"]
        command = serializer.validated_data["command"]

        try:
            preview = build_sales_preview(
                shop_id=shop.id,
                command=command,
            )

        except ValueError as e:
            return Response(
                {
                    "success": False,
                    "error": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "data": preview,
            },
            status=status.HTTP_200_OK,
        )
class AIConfirmSaleAPIView(APIView):

    def post(self, request):

        serializer = AIConfirmSaleSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        shop = serializer.validated_data["shop"]
        command = serializer.validated_data["command"]

        invoice_number = serializer.validated_data[
            "invoice_number"
        ]

        sale_date = serializer.validated_data[
            "sale_date"
        ]

        discount = serializer.validated_data.get(
            "discount",
            Decimal("0.00")
        )

        try:

            # --------------------------------
            # STEP 1: Parse AI command
            # --------------------------------

            parsed = parse_sales_command(
                shop_id=shop.id,
                command=command
            )

            # --------------------------------
            # STEP 2: Build SaleCreateSerializer
            # --------------------------------

            sale_items = []

            for item in parsed["items"]:

                sale_items.append({
                    "product": item["product_id"],
                    "quantity": item["quantity"],
                })

            sale_data = {
                "shop": shop.id,
                "customer": parsed["customer_id"],
                "invoice_number": invoice_number,
                "sale_date": sale_date,
                "discount": discount,
                "items": sale_items,
            }

            # --------------------------------
            # STEP 3: Use existing sale system
            # --------------------------------

            sale_serializer = SaleCreateSerializer(
                data=sale_data
            )

            sale_serializer.is_valid(
                raise_exception=True
            )

            sale = sale_serializer.save()

            # --------------------------------
            # STEP 4: Return invoice information
            # --------------------------------

            response_serializer = InvoiceSerializer(
                sale
            )

            return Response(
                {
                    "success": True,
                    "message": "Sale created successfully.",
                    "data": response_serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        except ValueError as e:

            return Response(
                {
                    "success": False,
                    "error": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
class AISalesChatAPIView(APIView):

    def post(self, request):
        serializer = AISalesChatSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "errors": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        shop = serializer.validated_data["shop"]
        message = serializer.validated_data["message"].strip()

        normalized = " ".join(message.lower().split())

        confirmation_words = {
            "yes",
            "y",
            "confirm",
            "confirmed",
            "confirm sale",
            "yes please",
            "ok",
            "okay",
            "ok confirm",
            "haan",
            "han",
            "ha",
            "haan ji",
            "हाँ",
            "हां",
            "जी हाँ",
        }

        cancellation_words = {
            "no",
            "n",
            "cancel",
            "cancel sale",
            "no thanks",
            "nahi",
            "nahin",
            "na",
            "नहीं",
            "न",
            "मत करो",
        }

        try:

            if normalized in confirmation_words:

                result = confirm_pending_sale(
                    shop_id=shop.id
                )

            elif normalized in cancellation_words:

                result = cancel_pending_sale(
                    shop_id=shop.id
                )

            else:

                result = create_sales_chat_response(
                    shop_id=shop.id,
                    message=message,
                )

            return Response(
                {
                    "success": True,
                    "data": result,
                },
                status=status.HTTP_200_OK,
            )

        except ValueError as e:

            return Response(
                {
                    "success": False,
                    "error": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
class DashboardAPIView(APIView):

    def get(self, request):

        shop_id = request.query_params.get("shop")

        if not shop_id:
            return Response(
                {
                    "success": False,
                    "error": "shop parameter is required."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            shop_id = int(shop_id)
        except ValueError:
            return Response(
                {
                    "success": False,
                    "error": "Invalid shop ID."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        today = timezone.localdate()

        today_sales = Sale.objects.filter(
            shop_id=shop_id,
            sale_date=today,
            status="confirmed"
        )

        today_revenue = today_sales.aggregate(
            total=Sum("total_amount")
        )["total"] or Decimal("0.00")

        sales_count = today_sales.count()

        total_products = Product.objects.filter(
            shop_id=shop_id
        ).count()

        total_customers = Customer.objects.filter(
            shop_id=shop_id
        ).count()

        low_stock = Stock.objects.filter(
            shop_id=shop_id
        ).annotate(
            available_qty=ExpressionWrapper(
                F("quantity") - F("reserved_quantity"),
                 output_field=DecimalField(
                     max_digits=12,
                        decimal_places=2
                )
            )
        ).filter(
            available_qty__lte=F("product__minimum_stock")
        ).count()

        recent_sales = Sale.objects.filter(
            shop_id=shop_id
        ).select_related(
            "customer"
        ).order_by(
            "-id"
        )[:5]

        recent_sales_data = []

        for sale in recent_sales:

            recent_sales_data.append(
                {
                    "id": sale.id,
                    "invoice_number": sale.invoice_number,
                    "customer": (
                        sale.customer.name
                        if sale.customer
                        else "Walk-in Customer"
                    ),
                    "sale_date": str(sale.sale_date),
                    "total_amount": str(
                        sale.total_amount or Decimal("0.00")
                    ),
                    "status": sale.status,
                }
            )

        return Response(
            {
                "success": True,
                "data": {
                    "date": str(today),
                    "today_sales_count": sales_count,
                    "today_revenue": str(today_revenue),
                    "total_products": total_products,
                    "total_customers": total_customers,
                    "low_stock_products": low_stock,
                    "recent_sales": recent_sales_data,
                }
            },
            status=status.HTTP_200_OK
        )
class SalesReportAPIView(APIView):

    def get(self, request):
        shop_id = request.query_params.get("shop")

        if not shop_id:
            return Response(
                {
                    "success": False,
                    "error": "shop parameter is required."
                },
                status=400
            )

        try:
            shop_id = int(shop_id)
        except ValueError:
            return Response(
                {
                    "success": False,
                    "error": "Invalid shop ID."
                },
                status=400
            )

        today = timezone.localdate()

        from_date = request.query_params.get("from")
        to_date = request.query_params.get("to")

        if not from_date:
            from_date = str(today)

        if not to_date:
            to_date = str(today)

        sales = Sale.objects.filter(
            shop_id=shop_id,
            sale_date__range=[from_date, to_date],
            status="confirmed"
        )

        summary = sales.aggregate(
            total_revenue=Sum("total_amount"),
            total_tax=Sum("tax_amount"),
            total_discount=Sum("discount")
        )

        total_revenue = summary["total_revenue"] or Decimal("0.00")
        total_tax = summary["total_tax"] or Decimal("0.00")
        total_discount = summary["total_discount"] or Decimal("0.00")

        recent_sales = sales.select_related(
            "customer"
        ).order_by("-id")[:20]

        sales_data = []

        for sale in recent_sales:
            sales_data.append({
                "id": sale.id,
                "invoice_number": sale.invoice_number,
                "customer": (
                    sale.customer.name
                    if sale.customer
                    else "Walk-in Customer"
                ),
                "sale_date": str(sale.sale_date),
                "subtotal": str(sale.subtotal or Decimal("0.00")),
                "tax_amount": str(sale.tax_amount or Decimal("0.00")),
                "discount": str(sale.discount or Decimal("0.00")),
                "total_amount": str(
                    sale.total_amount or Decimal("0.00")
                ),
                "status": sale.status,
            })

        return Response(
            {
                "success": True,
                "data": {
                    "shop_id": shop_id,
                    "from_date": from_date,
                    "to_date": to_date,
                    "sales_count": sales.count(),
                    "total_revenue": str(total_revenue),
                    "total_tax": str(total_tax),
                    "total_discount": str(total_discount),
                    "sales": sales_data,
                }
            },
            status=200
        )
    
class TopProductsReportAPIView(APIView):

    def get(self, request):
        shop_id = request.query_params.get("shop")

        if not shop_id:
            return Response(
                {
                    "success": False,
                    "error": "shop parameter is required."
                },
                status=400
            )

        try:
            shop_id = int(shop_id)
        except ValueError:
            return Response(
                {
                    "success": False,
                    "error": "Invalid shop ID."
                },
                status=400
            )

        from_date = request.query_params.get("from")
        to_date = request.query_params.get("to")

        today = timezone.localdate()

        if not from_date:
            from_date = str(today)

        if not to_date:
            to_date = str(today)

        sale_items = SaleItem.objects.filter(
            sale__shop_id=shop_id,
            sale__sale_date__range=[from_date, to_date],
            sale__status="confirmed"
        )

        products = (
            sale_items
            .values(
                "product_id",
                "product__name",
                "product__sku"
            )
            .annotate(
                quantity_sold=Sum("quantity"),
                sales_revenue=Sum("total")
            )
            .order_by("-quantity_sold")
        )

        products_data = []

        for product in products:
            products_data.append({
                "product_id": product["product_id"],
                "product_name": product["product__name"],
                "sku": product["product__sku"],
                "quantity_sold": str(product["quantity_sold"]),
                "sales_revenue": str(
                    product["sales_revenue"] or Decimal("0.00")
                ),
            })

        return Response(
            {
                "success": True,
                "data": {
                    "shop_id": shop_id,
                    "from_date": from_date,
                    "to_date": to_date,
                    "products": products_data,
                }
            },
            status=200
        )