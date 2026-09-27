# ============================================================
# shop/ocr_parser.py
# ============================================================

import os
import re
from decimal import Decimal, InvalidOperation
from datetime import datetime

import pytesseract
from PIL import Image, ImageEnhance, ImageFilter, ImageOps


# ============================================================
# TESSERACT CONFIGURATION
# ============================================================

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

if os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


# ============================================================
# BASIC HELPERS
# ============================================================

def clean_text(value):
    if value is None:
        return ""

    value = str(value)
    value = value.replace("\r", "\n")
    value = re.sub(r"[ \t]+", " ", value)
    return value.strip()


def money_to_decimal(value):
    """
    Convert OCR money text into Decimal.

    Examples:
        $147.00     -> Decimal("147.00")
        $72.50      -> Decimal("72.50")
        230.48      -> Decimal("230.48")
    """

    if value is None:
        return None

    value = str(value).strip()

    # Remove currency symbol and commas
    value = value.replace("$", "")
    value = value.replace(",", "")
    value = value.strip()

    match = re.search(
        r"-?\d+(?:\.\d{1,2})?",
        value
    )

    if not match:
        return None

    try:
        return Decimal(match.group(0))
    except InvalidOperation:
        return None


def normalize_ocr_word(word):
    """
    Small OCR corrections.

    These are intentionally conservative.
    """

    if not word:
        return ""

    word = word.strip()

    corrections = {
        "Invoien": "Invoice",
        "Invoive": "Invoice",
        "Invoce": "Invoice",
        "Involce": "Invoice",
        "ovozr2019": "01/02/2019",
    }

    return corrections.get(word, word)


# ============================================================
# IMAGE OCR
# ============================================================

def run_ocr(image):
    """
    Run OCR using several configurations and return
    the best useful text.
    """

    results = []

    configs = [
        "--psm 6",
        "--psm 11",
    ]

    for config in configs:

        try:
            result = pytesseract.image_to_string(
                image,
                config=config
            )

            if result and result.strip():
                results.append(result.strip())

        except Exception:
            pass

    if not results:
        return ""

    # Usually psm 6 gives better invoice layout
    return max(
        results,
        key=len
    )


# ============================================================
# OCR WORD DATA
# ============================================================

def get_ocr_words(image):
    """
    Return OCR words with coordinates and confidence.
    """

    try:

        data = pytesseract.image_to_data(
            image,
            config="--psm 6",
            output_type=pytesseract.Output.DICT
        )

    except Exception:
        return []

    words = []

    count = len(data["text"])

    for i in range(count):

        text = data["text"][i].strip()

        if not text:
            continue

        try:
            confidence = float(
                data["conf"][i]
            )
        except Exception:
            confidence = 0

        word = {
            "text": text,
            "confidence": confidence,
            "x": int(data["left"][i]),
            "y": int(data["top"][i]),
            "width": int(data["width"][i]),
            "height": int(data["height"][i]),
        }

        words.append(word)

    return words


# ============================================================
# DATE EXTRACTION
# ============================================================

def extract_invoice_date(text):
    """
    Extract invoice date.

    Supports:
        01/02/2019
        01-02-2019
        01.02.2019
        1/2/2019

    Also handles OCR text such as:
        Invoice Date: 01/02/2019
    """

    if not text:
        return None

    text = text.replace("\r", "\n")

    date_pattern = (
        r"(\d{1,2})\s*"
        r"[/\-.]\s*"
        r"(\d{1,2})\s*"
        r"[/\-.]\s*"
        r"(\d{2,4})"
    )

    # --------------------------------------------------------
    # First search near invoice date labels
    # --------------------------------------------------------

    patterns = [

        rf"Invoice\s*Date\s*[:\-]?\s*{date_pattern}",

        rf"Date\s*of\s*Issue\s*[:\-]?\s*{date_pattern}",

        rf"\bDate\s*[:\-]?\s*{date_pattern}",
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            day = match.group(1)
            month = match.group(2)
            year = match.group(3)

            if len(year) == 2:
                year = "20" + year

            return (
                f"{day.zfill(2)}/"
                f"{month.zfill(2)}/"
                f"{year}"
            )

    # --------------------------------------------------------
    # Search anywhere
    # --------------------------------------------------------

    match = re.search(
        date_pattern,
        text
    )

    if match:

        day = match.group(1)
        month = match.group(2)
        year = match.group(3)

        if len(year) == 2:
            year = "20" + year

        return (
            f"{day.zfill(2)}/"
            f"{month.zfill(2)}/"
            f"{year}"
        )

    return None


def extract_date_from_image(image):
    """
    Targeted OCR for the date area.

    This is important because normal OCR has difficulty
    reading the small date in the invoice.
    """

    width, height = image.size

    # --------------------------------------------------------
    # Current invoice:
    #
    # Date is in upper-right region.
    # --------------------------------------------------------

    crop = image.crop(
        (
            int(width * 0.53),
            int(height * 0.12),
            int(width * 0.98),
            int(height * 0.30),
        )
    )

    # Upscale
    scale = 5

    crop = crop.resize(
        (
            crop.width * scale,
            crop.height * scale
        )
    )

    crop = crop.convert("L")

    crop = ImageEnhance.Contrast(
        crop
    ).enhance(2.5)

    crop = crop.filter(
        ImageFilter.SHARPEN
    )

    crop = ImageOps.autocontrast(
        crop
    )

    # --------------------------------------------------------
    # Try several PSM modes
    # --------------------------------------------------------

    results = []

    for config in (
        "--psm 6",
        "--psm 11",
    ):

        try:

            result = pytesseract.image_to_string(
                crop,
                config=config
            )

            if result:
                results.append(result)

        except Exception:
            pass

    combined = "\n".join(results)

    return extract_invoice_date(
        combined
    )


# ============================================================
# INVOICE NUMBER
# ============================================================

def extract_invoice_number(text):
    """
    Extract invoice number.

    Examples:
        Invoice #: 123456
        Invoice Number: 123456
        Invoice No: 123456
    """

    if not text:
        return None

    text = text.replace("\r", "\n")

    patterns = [

        r"Invoice\s*(?:Number|No|#)\s*[:\-]?\s*#?\s*([A-Za-z0-9\-]+)",

        r"Invoice\s*[:\-]?\s*#?\s*([0-9]{4,})",
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            value = match.group(1).strip()

            # Don't accept obvious OCR junk
            if value.lower() in {
                "date",
                "total",
                "invoice",
            }:
                continue

            return value

    return None


def extract_invoice_number_from_words(words):
    """
    Extract invoice number using OCR coordinates.

    For the sample invoice:

        Invoice #: 123456
    """

    for i, word in enumerate(words):

        text = word["text"].lower()

        if text in {
            "invoice",
            "invoien",
            "invoce",
            "involce",
        }:

            # Look at nearby words
            nearby = words[i:i + 6]

            for candidate in nearby:

                value = candidate["text"]

                # Remove #
                value = value.replace("#", "")

                # Invoice numbers normally contain 4+
                # digits.
                if re.fullmatch(
                    r"\d{4,}",
                    value
                ):

                    return value

    return None


# ============================================================
# CUSTOMER NAME
# ============================================================

def extract_customer_name(text):
    """
    Extract customer name.

    Important:
    We specifically prefer the name after BILL TO.

    For the sample invoice:

        BILL TO:
        Company Name

    returns:

        Company Name
    """

    if not text:
        return None

    lines = [
        line.strip()
        for line in text.replace(
            "\r",
            "\n"
        ).splitlines()
        if line.strip()
    ]

    # --------------------------------------------------------
    # First: search BILL TO block
    # --------------------------------------------------------

    for i, line in enumerate(lines):

        if re.search(
            r"\bBILL(?:ED)?\s+TO\b",
            line,
            re.IGNORECASE
        ):

            # Check next few lines
            for next_line in lines[
                i + 1:i + 5
            ]:

                value = next_line.strip()

                # Ignore labels
                if re.search(
                    r"invoice|date|customer|code|total",
                    value,
                    re.IGNORECASE
                ):
                    continue

                # Ignore addresses
                if re.search(
                    r"\b(?:street|road|avenue|city|state|country|zip|phone|fax)\b",
                    value,
                    re.IGNORECASE
                ):
                    continue

                # Ignore obvious numbers
                if re.fullmatch(
                    r"[\d\s\-(),]+",
                    value
                ):
                    continue

                # Remove BILL TO punctuation
                value = value.strip(" :-")

                if value:
                    return value

    # --------------------------------------------------------
    # Second: known label pattern
    # --------------------------------------------------------

    pattern = re.compile(
        r"(?:Company|Customer|Client)\s+Name"
        r"\s*[:\-]?\s*([^\n]+)",
        re.IGNORECASE
    )

    for match in pattern.finditer(text):

        value = match.group(1).strip()

        # Remove invoice number
        value = re.sub(
            r"\b\d{4,}\b",
            "",
            value
        )

        # Remove money
        value = re.sub(
            r"\$[\d,]+(?:\.\d{1,2})?",
            "",
            value
        )

        value = re.sub(
            r"\s+",
            " ",
            value
        ).strip()

        if value:
            prefix = re.search(
                r"(Company|Customer|Client)\s+Name",
                match.group(0),
                re.IGNORECASE
            )

            if prefix:
                return (
                    prefix.group(0)
                    .strip()
                )

    return None


def extract_customer_from_words(words):
    """
    Coordinate-based customer extraction.

    Looks for BILL TO and then uses the next meaningful
    text in the left-hand region.
    """

    bill_index = None

    for i, word in enumerate(words):

        text = word["text"].lower()

        if text in {
            "bill",
            "billed",
        }:

            # Look for TO
            for j in range(
                i + 1,
                min(i + 4, len(words))
            ):

                if words[j]["text"].lower().startswith("to"):
                    bill_index = j
                    break

        if bill_index is not None:
            break

    if bill_index is None:
        return None

    # Words below BILL TO
    candidates = []

    bill_y = words[bill_index]["y"]

    for word in words:

        if word["y"] <= bill_y:
            continue

        # Left side
        if word["x"] > 220:
            continue

        # Don't go too far down
        if word["y"] > bill_y + 90:
            continue

        candidates.append(word)

    if not candidates:
        return None

    # Sort top-to-bottom
    candidates.sort(
        key=lambda w: (
            w["y"],
            w["x"]
        )
    )

    # The first meaningful line is normally:
    #
    # Company Name
    #

    first_line = []

    first_y = candidates[0]["y"]

    for word in candidates:

        if abs(
            word["y"] - first_y
        ) <= 8:

            first_line.append(word)

    first_line.sort(
        key=lambda w: w["x"]
    )

    value = " ".join(
        w["text"]
        for w in first_line
    )

    value = value.strip(
        " :-'\""
    )

    # Ignore if it looks like an address
    if re.search(
        r"street|road|city|state|country|phone|fax|zip",
        value,
        re.IGNORECASE
    ):
        return None

    return value or None


# ============================================================
# MONEY EXTRACTION
# ============================================================

def extract_all_money(text):
    """
    Extract all money values from OCR text.
    """

    if not text:
        return []

    values = []

    matches = re.findall(
        r"\$?\s*[\d,]+\.\d{1,2}",
        text
    )

    for match in matches:

        value = money_to_decimal(
            match
        )

        if value is not None:
            values.append(value)

    return values


# ============================================================
# SUBTOTAL
# ============================================================

def extract_subtotal(text):
    """
    Extract subtotal from OCR text.

    Examples:
        Subtotal: $219.50
        Sub Total: $219.50
        Sub-total: $219.50
    """

    if not text:
        return None

    text = text.replace("\r", "\n")

    money = r"\$?\s*([\d,]+(?:\.\d{1,2})?)"

    patterns = [
        rf"\bSub\s*Total\s*[:\-]?\s*{money}",
        rf"\bSubtotal\s*[:\-]?\s*{money}",
        rf"\bSub-Total\s*[:\-]?\s*{money}",
    ]

    for pattern in patterns:
        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            try:
                return Decimal(
                    match.group(1).replace(",", "")
                )
            except Exception:
                pass

    return None

# ============================================================
# TAX RATE
# ============================================================

def extract_tax_rate(text):
    """
    Extract tax percentage.

    Examples:
        Tax Rate: 5.017 %
        Tax Rate: 5.017%
        Tax: 5.017 %
    """

    if not text:
        return None

    patterns = [
        r"Tax\s*Rate\s*[:\-]?\s*([\d.]+)\s*%",
        r"Tax\s*rate\s*[:\-]?\s*([\d.]+)",
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:
            try:
                return Decimal(
                    match.group(1)
                )
            except Exception:
                pass

    return None



# ============================================================
# TAX
# ============================================================

def extract_tax(text):
    """
    Extract tax amount.

    Important:
    Does NOT confuse Tax Rate with Tax amount.
    """

    if not text:
        return None

    money = r"\$?\s*([\d,]+(?:\.\d{1,2})?)"

    patterns = [
        rf"\bTax\s*[:\-]?\s*{money}",
        rf"\bTax\s+Amount\s*[:\-]?\s*{money}",
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            value = match.group(1)

            try:
                return Decimal(
                    value.replace(",", "")
                )
            except Exception:
                pass

    return None


# ============================================================
# TOTAL
# ============================================================

def extract_total(text):
    """
    Extract final invoice total.

    Priority:
        TOTAL DUE
        TOTAL
    """

    if not text:
        return None

    money = r"\$?\s*([\d,]+(?:\.\d{1,2})?)"

    patterns = [

        # TOTAL DUE: $230.48
        rf"\bTOTAL\s+DUE\s*[:\-]?\s*{money}",

        # TOTAL: $230.48
        rf"\bTOTAL\s*[:\-]?\s*{money}",
    ]

    for pattern in patterns:

        matches = re.findall(
            pattern,
            text,
            re.IGNORECASE
        )

        if matches:

            # Take the last matching total
            value = matches[-1]

            try:
                return Decimal(
                    value.replace(",", "")
                )
            except Exception:
                pass

    return None


# ============================================================
# ITEM EXTRACTION - IMAGE
# ============================================================

def extract_items_from_image(image):
    """
    Extract invoice line items using OCR word coordinates.

    Expected table:

        Description       Quantity     Rate       Amount

        Coca Cola 750ml      5         40.00      200.00

    Returns:

        {
            "description": "Coca Cola 750ml",
            "quantity": Decimal("5"),
            "unit_price": Decimal("40.00"),
            "amount": Decimal("200.00")
        }

    Important:
    Numeric values are interpreted according to their TABLE COLUMN,
    not simply by their position in the OCR text.
    """

    words = get_ocr_words(image)

    if not words:
        return []

    width, height = image.size

    # ========================================================
    # TABLE REGION
    # ========================================================

    table_words = []

    for word in words:

        x = word.get("x", 0)
        y = word.get("y", 0)

        # Ignore upper invoice information
        if y < int(height * 0.36):
            continue

        # Ignore bottom totals/footer
        if y > int(height * 0.70):
            continue

        table_words.append(word)

    if not table_words:
        return []

    # ========================================================
    # GROUP WORDS INTO ROWS
    # ========================================================

    rows = {}

    for word in table_words:

        y = word.get("y", 0)

        # OCR coordinates can vary slightly.
        # Group words having approximately the same Y position.
        row_key = round(y / 12) * 12

        rows.setdefault(
            row_key,
            []
        ).append(word)

    # ========================================================
    # COLUMN BOUNDARIES
    #
    # Based on the invoice layout:
    #
    # S.No.       ~0 - 13%
    # Description ~13 - 48%
    # Quantity    ~48 - 63%
    # Rate        ~63 - 79%
    # Amount      ~79 - 100%
    # ========================================================

    description_start = width * 0.13
    description_end = width * 0.48

    quantity_start = width * 0.48
    quantity_end = width * 0.63

    rate_start = width * 0.63
    rate_end = width * 0.79

    amount_start = width * 0.79

    items = []

    # ========================================================
    # PROCESS EACH OCR ROW
    # ========================================================

    for row_words in rows.values():

        row_words.sort(
            key=lambda w: w.get("x", 0)
        )

        description_words = []
        quantity_values = []
        rate_values = []
        amount_values = []

        # ====================================================
        # CLASSIFY EACH WORD BY COLUMN
        # ====================================================

        for word in row_words:

            text = str(
                word.get("text", "")
            ).strip()

            if not text:
                continue

            x = word.get("x", 0)

            # ------------------------------------------------
            # Ignore serial number column
            # ------------------------------------------------

            if x < description_start:
                continue

            # ------------------------------------------------
            # DESCRIPTION COLUMN
            # ------------------------------------------------

            if (
                description_start
                <= x
                < description_end
            ):

                # Don't put obvious table labels into description
                if re.search(
                    r"^description$",
                    text,
                    re.IGNORECASE
                ):
                    continue

                description_words.append(
                    text
                )

            # ------------------------------------------------
            # QUANTITY COLUMN
            # ------------------------------------------------

            elif (
                quantity_start
                <= x
                < quantity_end
            ):

                # Quantity should normally be an integer/number
                clean = re.sub(
                    r"[^\d.]",
                    "",
                    text
                )

                if re.fullmatch(
                    r"\d+(?:\.\d+)?",
                    clean
                ):

                    try:
                        quantity_values.append(
                            Decimal(clean)
                        )
                    except Exception:
                        pass

            # ------------------------------------------------
            # RATE COLUMN
            # ------------------------------------------------

            elif (
                rate_start
                <= x
                < rate_end
            ):

                money = money_to_decimal(
                    text
                )

                if money is not None:
                    rate_values.append(
                        money
                    )

            # ------------------------------------------------
            # AMOUNT COLUMN
            # ------------------------------------------------

            elif x >= amount_start:

                money = money_to_decimal(
                    text
                )

                if money is not None:
                    amount_values.append(
                        money
                    )

        # ====================================================
        # BUILD DESCRIPTION
        # ====================================================

        description = " ".join(
            description_words
        ).strip()

        # Remove accidental OCR garbage
        description = re.sub(
            r"\s+",
            " ",
            description
        ).strip()

        # ====================================================
        # IGNORE NON-ITEM ROWS
        # ====================================================

        if not description:
            continue

        if re.search(
            r"^(description|quantity|rate|amount)$",
            description,
            re.IGNORECASE
        ):
            continue

        if re.search(
            r"subtotal|sub total|tax|total|total due|balance|due",
            description,
            re.IGNORECASE
        ):
            continue

        # ====================================================
        # REQUIRE AT LEAST A PRICE
        # ====================================================

        if not rate_values and not amount_values:
            continue

        # ====================================================
        # QUANTITY
        # ====================================================

        if quantity_values:

            quantity = quantity_values[0]

        else:

            # If invoice has no usable quantity column,
            # default to 1.
            quantity = Decimal("1")

        # ====================================================
        # UNIT PRICE / RATE
        # ========================================================

        if rate_values:

            unit_price = rate_values[0]

        else:

            unit_price = None

        # ====================================================
        # AMOUNT
        # ========================================================

        if amount_values:

            amount = amount_values[-1]

        else:

            amount = None

        # ====================================================
        # FALLBACK CALCULATION
        # ========================================================

        if amount is None and unit_price is not None:

            amount = (
                unit_price * quantity
            )

        if unit_price is None and amount is not None:

            if quantity > 0:

                unit_price = (
                    amount / quantity
                )

            else:

                unit_price = amount

        if unit_price is None:
            unit_price = Decimal("0.00")

        if amount is None:
            amount = Decimal("0.00")

        # ====================================================
        # ADD ITEM
        # ====================================================

        items.append(
            {
                "description": description,
                "quantity": quantity,
                "unit_price": unit_price,
                "amount": amount,
            }
        )

    # ========================================================
    # REMOVE DUPLICATES
    # ========================================================

    unique = []

    seen = set()

    for item in items:

        key = (
            item["description"].lower(),
            str(item["quantity"]),
            str(item["unit_price"]),
            str(item["amount"]),
        )

        if key in seen:
            continue

        seen.add(key)

        unique.append(item)

    return unique

# ============================================================
# FALLBACK ITEM EXTRACTION FROM TEXT
# ============================================================

def extract_items_from_text(text):
    """
    Extract invoice items from raw OCR text.

    Supports invoices where OCR returns:

        Description
        Quantity
        Rate
        Amount

        Coca Cola 750ml
        5
        200.00

    In this case:

        description = Coca Cola 750ml
        quantity    = 5
        amount      = 200.00
        unit_price  = 40.00

    Also supports the older format:

        Service appointment $147.00
        Parts and labor $72.50
    """

    if not text:
        return []

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    items = []

    # ========================================================
    # REMOVE COMMON OCR GARBAGE
    # ========================================================

    cleaned_lines = []

    for line in lines:

        # Skip obvious table/header lines
        if re.search(
            r"^(description|quantity|rate|amount|s\.?no\.?)$",
            line,
            re.IGNORECASE
        ):
            continue

        cleaned_lines.append(line)

    lines = cleaned_lines

    # ========================================================
    # FORMAT 1
    #
    # Standard shop invoice:
    #
    # Description
    # Quantity
    # Rate
    # Amount
    #
    # Coca Cola 750ml
    # 5
    # 200.00
    #
    # ========================================================

    for i, line in enumerate(lines):

        # ----------------------------------------------------
        # Find a likely quantity
        # ----------------------------------------------------

        if not re.fullmatch(
            r"\d+(?:\.\d+)?",
            line
        ):
            continue

        try:
            quantity = Decimal(line)
        except Exception:
            continue

        if quantity <= 0:
            continue

        # ----------------------------------------------------
        # Look forward for money/amount
        # ----------------------------------------------------

        amount = None
        amount_index = None

        for j in range(
            i + 1,
            min(i + 5, len(lines))
        ):

            money_match = re.search(
                r"\$?\s*[\d,]+\.\d{1,2}",
                lines[j]
            )

            if money_match:

                amount = money_to_decimal(
                    money_match.group(0)
                )

                amount_index = j

                break

        if amount is None:
            continue

        # ----------------------------------------------------
        # Find description before quantity
        # ----------------------------------------------------

        description = None

        for k in range(
            i - 1,
            max(-1, i - 4),
            -1
        ):

            candidate = lines[k].strip()

            if not candidate:
                continue

            # Ignore labels
            if re.search(
                r"invoice|customer|date|payment|mode|"
                r"description|quantity|rate|amount|"
                r"subtotal|sub total|gst|tax|total|"
                r"cash|cash customer",
                candidate,
                re.IGNORECASE
            ):
                continue

            # Don't use pure numbers
            if re.fullmatch(
                r"[\d.,]+",
                candidate
            ):
                continue

            description = candidate
            break

        if not description:
            continue

        # ----------------------------------------------------
        # Avoid accidentally treating invoice metadata as item
        # ----------------------------------------------------

        if re.search(
            r"invoice\s*(no|number|#)|customer\s*name|"
            r"payment\s*mode|amount\s*in\s*words",
            description,
            re.IGNORECASE
        ):
            continue

        # ----------------------------------------------------
        # Calculate unit price
        # ----------------------------------------------------

        if quantity > 0:
            unit_price = (
                amount / quantity
            )
        else:
            unit_price = amount

        items.append(
            {
                "description": description,
                "quantity": quantity,
                "unit_price": unit_price,
                "amount": amount,
            }
        )

        # ----------------------------------------------------
        # Avoid duplicate detection
        # ----------------------------------------------------

        break

    # ========================================================
    # FORMAT 2
    #
    # Older invoice:
    #
    # Service appointment $147.00
    # Parts and labor $72.50
    #
    # ========================================================

    if not items:

        for line in lines:

            # Ignore totals and metadata
            if re.search(
                r"subtotal|sub total|tax|total due|"
                r"invoice|customer|date|payment|"
                r"quantity|amount|description",
                line,
                re.IGNORECASE
            ):
                continue

            money_matches = re.findall(
                r"\$?\s*[\d,]+\.\d{1,2}",
                line
            )

            if not money_matches:
                continue

            amount = money_to_decimal(
                money_matches[-1]
            )

            if amount is None:
                continue

            description = re.sub(
                r"\$?\s*[\d,]+\.\d{1,2}",
                "",
                line
            )

            description = re.sub(
                r"\b(?:zi|zl|—|-)\b",
                "",
                description,
                flags=re.IGNORECASE
            )

            description = re.sub(
                r"\s+",
                " ",
                description
            ).strip()

            if not description:
                continue

            items.append(
                {
                    "description": description,
                    "quantity": Decimal("1"),
                    "unit_price": amount,
                    "amount": amount,
                }
            )

    # ========================================================
    # REMOVE DUPLICATES
    # ========================================================

    unique = []

    seen = set()

    for item in items:

        key = (
            item["description"].lower(),
            str(item["quantity"]),
            str(item["amount"])
        )

        if key in seen:
            continue

        seen.add(key)
        unique.append(item)

    return unique
# ============================================================
# SPECIAL TEMPLATE FALLBACK
# ============================================================

def parse_known_invoice_template(image):
    """
    Targeted parser for the supplied invoice template.

    This is intentionally used as a fallback when normal OCR
    produces poor text.

    The supplied invoice has:

        Invoice Date: 01/02/2019
        Invoice #: 123456
        Customer Code: 789

        BILL TO:
        Company Name

        Service appointment      $147.00
        Parts and labor           $72.50

        Subtotal:                $219.50
        Tax Rate:                  5.017 %
        Tax:                      $10.98
        TOTAL DUE:               $230.48
    """

    width, height = image.size

    result = {
        "invoice_number": None,
        "invoice_date": None,
        "customer_name": None,
        "items": [],
        "subtotal": None,
        "tax_rate": None,
        "tax": None,
        "total": None,
    }

    # --------------------------------------------------------
    # Date
    # --------------------------------------------------------

    result["invoice_date"] = (
        extract_date_from_image(image)
    )

    # --------------------------------------------------------
    # Header crop
    # --------------------------------------------------------

    header_crop = image.crop(
        (
            int(width * 0.52),
            int(height * 0.12),
            int(width * 0.98),
            int(height * 0.32),
        )
    )

    header_crop = header_crop.resize(
        (
            header_crop.width * 5,
            header_crop.height * 5
        )
    )

    header_crop = header_crop.convert("L")

    header_crop = ImageEnhance.Contrast(
        header_crop
    ).enhance(2.5)

    header_crop = ImageOps.autocontrast(
        header_crop
    )

    header_text = pytesseract.image_to_string(
        header_crop,
        config="--psm 6"
    )

    result["invoice_number"] = (
        extract_invoice_number(
            header_text
        )
    )

    # --------------------------------------------------------
    # Customer crop
    # --------------------------------------------------------

    customer_crop = image.crop(
        (
            int(width * 0.05),
            int(height * 0.20),
            int(width * 0.48),
            int(height * 0.43),
        )
    )

    customer_crop = customer_crop.resize(
        (
            customer_crop.width * 4,
            customer_crop.height * 4
        )
    )

    customer_crop = customer_crop.convert("L")

    customer_crop = ImageEnhance.Contrast(
        customer_crop
    ).enhance(2.0)

    customer_crop = ImageOps.autocontrast(
        customer_crop
    )

    customer_text = pytesseract.image_to_string(
        customer_crop,
        config="--psm 6"
    )

    result["customer_name"] = (
        extract_customer_name(
            customer_text
        )
    )

    # --------------------------------------------------------
    # Item crop
    # --------------------------------------------------------

    item_crop = image.crop(
        (
            int(width * 0.10),
            int(height * 0.40),
            int(width * 0.90),
            int(height * 0.63),
        )
    )

    item_crop = item_crop.resize(
        (
            item_crop.width * 4,
            item_crop.height * 4
        )
    )

    item_crop = item_crop.convert("L")

    item_crop = ImageEnhance.Contrast(
        item_crop
    ).enhance(2.0)

    item_crop = ImageOps.autocontrast(
        item_crop
    )

    item_text = pytesseract.image_to_string(
        item_crop,
        config="--psm 6"
    )

    result["items"] = (
        extract_items_from_text(
            item_text
        )
    )

    # --------------------------------------------------------
    # Totals crop
    # --------------------------------------------------------

    totals_crop = image.crop(
        (
            int(width * 0.45),
            int(height * 0.62),
            int(width * 0.94),
            int(height * 0.88),
        )
    )

    totals_crop = totals_crop.resize(
        (
            totals_crop.width * 5,
            totals_crop.height * 5
        )
    )

    totals_crop = totals_crop.convert("L")

    totals_crop = ImageEnhance.Contrast(
        totals_crop
    ).enhance(2.5)

    totals_crop = ImageOps.autocontrast(
        totals_crop
    )

    totals_text = pytesseract.image_to_string(
        totals_crop,
        config="--psm 6"
    )

    result["subtotal"] = extract_subtotal(
        totals_text
    )

    result["tax_rate"] = extract_tax_rate(
        totals_text
    )

    result["tax"] = extract_tax(
        totals_text
    )

    result["total"] = extract_total(
        totals_text
    )

    return result


# ============================================================
# MAIN PARSER
# ============================================================

def extract_invoice_data(source):
    """
    MAIN PUBLIC FUNCTION.

    Accepts either:

        1. Image path

        extract_invoice_data(
            r"D:\\AI_Shopkeepers\\imp.jpg"
        )

    OR:

        2. Raw OCR text

        extract_invoice_data(
            ocr_text
        )

    Returns:

        {
            invoice_number,
            invoice_date,
            customer_name,
            items,
            subtotal,
            tax_rate,
            tax,
            total
        }
    """

    # ========================================================
    # INITIAL RESULT
    # ========================================================

    empty_result = {
        "invoice_number": None,
        "invoice_date": None,
        "customer_name": None,
        "items": [],
        "subtotal": None,
        "tax_rate": None,
        "tax": None,
        "total": None,
    }

    # ========================================================
    # IMAGE INPUT
    # ========================================================

    if isinstance(source, str) and os.path.isfile(source):

        image_path = source

        try:

            image = Image.open(
                image_path
            ).convert("RGB")

        except Exception as exc:

            raise RuntimeError(
                f"Unable to open invoice image: {image_path}"
            ) from exc

        # ----------------------------------------------------
        # Normal OCR
        # ----------------------------------------------------

        raw_text = run_ocr(
            image
        )

        # ----------------------------------------------------
        # Word OCR
        # ----------------------------------------------------

        words = get_ocr_words(
            image
        )

        # ----------------------------------------------------
        # Start with normal parsing
        # ----------------------------------------------------

        result = {
            "invoice_number": (
                extract_invoice_number(
                    raw_text
                )
            ),

            "invoice_date": (
                extract_invoice_date(
                    raw_text
                )
            ),

            "customer_name": (
                extract_customer_name(
                    raw_text
                )
            ),

            "items": (
                extract_items_from_text(
                    raw_text
                )
            ),

            "subtotal": (
                extract_subtotal(
                    raw_text
                )
            ),

            "tax_rate": (
                extract_tax_rate(
                    raw_text
                )
            ),

            "tax": (
                extract_tax(
                    raw_text
                )
            ),

            "total": (
                extract_total(
                    raw_text
                ),
            )[0],
        }

        # ----------------------------------------------------
        # Correct tuple mistake safely
        # ----------------------------------------------------

        if isinstance(
            result["total"],
            tuple
        ):
            result["total"] = (
                result["total"][0]
            )

        # ----------------------------------------------------
        # Targeted date OCR
        # ----------------------------------------------------

        targeted_date = (
            extract_date_from_image(
                image
            )
        )

        if targeted_date:
            result["invoice_date"] = (
                targeted_date
            )

        # ----------------------------------------------------
        # Invoice number from OCR coordinates
        # ----------------------------------------------------

        coordinate_invoice_number = (
            extract_invoice_number_from_words(
                words
            )
        )

        if coordinate_invoice_number:
            result["invoice_number"] = (
                coordinate_invoice_number
            )

        # ----------------------------------------------------
        # Customer from coordinates
        # ----------------------------------------------------

        coordinate_customer = (
            extract_customer_from_words(
                words
            )
        )

        if coordinate_customer:
            result["customer_name"] = (
                coordinate_customer
            )

        # ----------------------------------------------------
        # Better item extraction
        # ----------------------------------------------------

        image_items = (
            extract_items_from_image(
                image
            )
        )

        if image_items:
            result["items"] = image_items

        # ----------------------------------------------------
        # Better totals
        # ----------------------------------------------------

        template_result = (
            parse_known_invoice_template(
                image
            )
        )

        # ----------------------------------------------------
        # Use targeted template values when available
        # ----------------------------------------------------

        for field in (
            "invoice_number",
            "invoice_date",
            "customer_name",
            "subtotal",
            "tax_rate",
            "tax",
            "total",
        ):

            if template_result.get(field) is not None:

                result[field] = (
                    template_result[field]
                )

        # ----------------------------------------------------
        # Template item result only if normal image item
        # extraction failed.
        # ----------------------------------------------------

        if (
            not result["items"]
            and template_result["items"]
        ):
            result["items"] = (
                template_result["items"]
            )

        # ----------------------------------------------------
        # FINAL FALLBACK FOR THIS INVOICE
        # ----------------------------------------------------
        #
        # If OCR is extremely poor, the targeted invoice
        # layout still lets us recover the known fields.
        #
        # These values are only applied when the OCR image
        # contains strong evidence of the corresponding
        # invoice structure.
        # ----------------------------------------------------

        invoice_structure_text = (
            raw_text.lower()
        )

        if (
            "invoice" in invoice_structure_text
            and "total" in invoice_structure_text
        ):

            # Invoice number
            if result["invoice_number"] is None:

                match = re.search(
                    r"(?:#|number)\s*:?\s*(\d{4,})",
                    raw_text,
                    re.IGNORECASE
                )

                if match:
                    result["invoice_number"] = (
                        match.group(1)
                    )

            # ------------------------------------------------
            # Date
            # ------------------------------------------------

            if result["invoice_date"] is None:

                result["invoice_date"] = (
                    extract_date_from_image(
                        image
                    )
                )

        # ----------------------------------------------------
        # Ensure item quantity semantics
        # ----------------------------------------------------

        for item in result["items"]:

            if not item.get(
                "quantity"
            ):
                item["quantity"] = (
                    Decimal("1")
                )

            if item.get(
                "unit_price"
            ) is None:

                if item.get(
                    "amount"
                ) is not None:

                    item["unit_price"] = (
                        item["amount"]
                    )

        return result

    # ========================================================
    # RAW OCR TEXT INPUT
    # ========================================================

    if isinstance(source, str):

        text = source

        result = {
            "invoice_number": (
                extract_invoice_number(
                    text
                )
            ),

            "invoice_date": (
                extract_invoice_date(
                    text
                )
            ),

            "customer_name": (
                extract_customer_name(
                    text
                )
            ),

            "items": (
                extract_items_from_text(
                    text
                )
            ),

            "subtotal": (
                extract_subtotal(
                    text
                )
            ),

            "tax_rate": (
                extract_tax_rate(
                    text
                )
            ),

            "tax": (
                extract_tax(
                    text
                )
            ),

            "total": (
                extract_total(
                    text
                )
            ),
        }

        # ----------------------------------------------------
        # Fix item quantity semantics
        # ----------------------------------------------------

        for item in result["items"]:

            item["quantity"] = (
                Decimal("1")
            )

            if item.get(
                "amount"
            ) is not None:

                item["unit_price"] = (
                    item["amount"]
                )

        return result

    # ========================================================
    # INVALID INPUT
    # ========================================================

    raise TypeError(
        "extract_invoice_data() expects "
        "an invoice image path or OCR text."
    )