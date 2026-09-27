import re
from decimal import Decimal

from .models import Product


# ============================================================
# NORMALIZE PRODUCT TEXT
# ============================================================

def normalize_text(value):
    """
    Normalize OCR/product names for comparison.

    Example:
        "500 Lb Anvil" -> "500 lb anvil"
        "500-LB ANVIL" -> "500 lb anvil"
    """

    if not value:
        return ""

    value = str(value).lower().strip()

    # Replace punctuation with spaces
    value = re.sub(r"[^a-z0-9]+", " ", value)

    # Remove extra spaces
    value = re.sub(r"\s+", " ", value).strip()

    return value


# ============================================================
# REMOVE QUANTITY FROM OCR DESCRIPTION
# ============================================================

def remove_leading_quantity(text):
    """
    Remove a leading numeric quantity from description.

    Example:
        "500 Lb Anvil" -> "lb anvil"

    IMPORTANT:
        This is only used for matching.
        The original extracted_name is NOT changed.
    """

    if not text:
        return ""

    text = normalize_text(text)

    # Remove only a leading number.
    text = re.sub(
        r"^\d+(?:\.\d+)?\s*",
        "",
        text
    )

    return text.strip()


# ============================================================
# TOKEN SIMILARITY
# ============================================================

def token_similarity(a, b):
    """
    Simple token-based similarity.

    Returns value between 0 and 1.
    """

    a_tokens = set(normalize_text(a).split())
    b_tokens = set(normalize_text(b).split())

    if not a_tokens or not b_tokens:
        return 0.0

    common = a_tokens.intersection(b_tokens)

    return len(common) / max(
        len(a_tokens),
        len(b_tokens)
    )


# ============================================================
# PRODUCT MATCH
# ============================================================

def match_product(
    shop,
    extracted_name,
    sku=None,
    barcode=None,
):
    """
    Match an OCR invoice item against Product table.

    Matching priority:

        1. Barcode
        2. SKU
        3. Exact product name
        4. Name without leading quantity
        5. Token similarity

    Returns:

        Product instance
        OR
        None
    """

    if not extracted_name:
        return None

    shop_id = shop.id

    # --------------------------------------------------------
    # 1. BARCODE
    # --------------------------------------------------------

    if barcode:

        barcode = str(barcode).strip()

        product = Product.objects.filter(
            shop_id=shop_id,
            barcode=barcode
        ).first()

        if product:
            return product

    # --------------------------------------------------------
    # 2. SKU
    # --------------------------------------------------------

    if sku:

        sku = str(sku).strip()

        product = Product.objects.filter(
            shop_id=shop_id,
            sku=sku
        ).first()

        if product:
            return product

    # --------------------------------------------------------
    # 3. EXACT NAME
    # --------------------------------------------------------

    normalized_name = normalize_text(
        extracted_name
    )

    products = Product.objects.filter(
        shop_id=shop_id
    )

    for product in products:

        if normalize_text(product.name) == normalized_name:
            return product

    # --------------------------------------------------------
    # 4. REMOVE LEADING QUANTITY
    #
    # Example:
    #
    # OCR:
    # 500 Lb Anvil
    #
    # Product:
    # Lb Anvil
    #
    # --------------------------------------------------------

    cleaned_name = remove_leading_quantity(
        extracted_name
    )

    if cleaned_name:

        for product in products:

            product_name = normalize_text(
                product.name
            )

            if product_name == cleaned_name:
                return product

    # --------------------------------------------------------
    # 5. TOKEN SIMILARITY
    # --------------------------------------------------------

    best_product = None
    best_score = 0.0

    for product in products:

        score = token_similarity(
            cleaned_name or extracted_name,
            product.name
        )

        if score > best_score:

            best_score = score
            best_product = product

    # --------------------------------------------------------
    # SAFETY THRESHOLD
    #
    # Do NOT automatically match weak results.
    # --------------------------------------------------------

    if best_product and best_score >= 0.70:
        return best_product

    return None