import pytesseract
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
import os


# ============================================================
# TESSERACT PATH
# ============================================================

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


# ============================================================
# IMAGE
# ============================================================

image_path = r"D:\AI_Shopkeepers\coca.jpg"

if not os.path.exists(image_path):
    print("ERROR: Image not found:")
    print(image_path)
    raise SystemExit

image = Image.open(image_path)

print("Image size:", image.size)


# ============================================================
# NORMAL OCR
# ============================================================

print("\n========== NORMAL OCR ==========\n")

text = pytesseract.image_to_string(
    image,
    config="--psm 6"
)

print(text)


# ============================================================
# DATE REGION OCR
# ============================================================

print("\n========== DATE OCR ==========\n")

# ------------------------------------------------------------
# IMPORTANT
#
# Your invoice has the date in the upper-right area.
#
# We crop a little wider than the exact date so that
# Tesseract can understand the context.
# ------------------------------------------------------------

width, height = image.size

# For your current invoice layout
date_crop = image.crop(
    (
        int(width * 0.55),
        int(height * 0.12),
        int(width * 0.98),
        int(height * 0.28),
    )
)


# ============================================================
# UPSCALE
# ============================================================

scale = 5

date_crop = date_crop.resize(
    (
        date_crop.width * scale,
        date_crop.height * scale
    )
)


# ============================================================
# GRAYSCALE
# ============================================================

date_crop = date_crop.convert("L")


# ============================================================
# CONTRAST
# ============================================================

date_crop = ImageEnhance.Contrast(date_crop).enhance(2.5)


# ============================================================
# SHARPEN
# ============================================================

date_crop = date_crop.filter(
    ImageFilter.SHARPEN
)


# ============================================================
# AUTOCONTRAST
# ============================================================

date_crop = ImageOps.autocontrast(date_crop)


# ============================================================
# SAVE DEBUG IMAGE
# ============================================================

debug_path = r"D:\AI_Shopkeepers\date_crop_debug.png"

date_crop.save(debug_path)

print("Date crop saved to:")
print(debug_path)


# ============================================================
# OCR WITH DIFFERENT PSM MODES
# ============================================================

configs = [
    "--psm 6",
    "--psm 7",
    "--psm 11",
    "--psm 13",
]

for config in configs:

    result = pytesseract.image_to_string(
        date_crop,
        config=config
    )

    print(
        f"\n--- {config} ---"
    )

    print(
        repr(result.strip())
    )


# ============================================================
# OCR WITH DIGIT WHITELIST
# ============================================================

print("\n========== DATE DIGIT OCR ==========\n")

digit_config = (
    "--psm 7 "
    "-c tessedit_char_whitelist=0123456789/-."
)

digit_result = pytesseract.image_to_string(
    date_crop,
    config=digit_config
)

print(
    repr(digit_result.strip())
)


print("\n========== END ==========")