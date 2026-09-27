from shop.ocr_parser import extract_invoice_data


IMAGE_PATH = r"D:\AI_Shopkeepers\coca.jpg"


print("\n========== PARSER TEST ==========\n")

try:
    data = extract_invoice_data(IMAGE_PATH)

    print("\n========== STRUCTURED DATA ==========\n")
    print(data)

except Exception as e:
    print("\n========== ERROR ==========\n")
    print(type(e).__name__, ":", e)

print("\n========== END ==========\n")