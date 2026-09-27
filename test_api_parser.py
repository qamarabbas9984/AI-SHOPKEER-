from shop.ocr_parser import extract_invoice_data


IMAGE_PATH = r"D:\AI_Shopkeepers\imp.jpg"


print("\n========== API/PARSER TEST ==========\n")

data = extract_invoice_data(IMAGE_PATH)

print("Invoice Number :", data.get("invoice_number"))
print("Invoice Date   :", data.get("invoice_date"))
print("Customer       :", data.get("customer_name"))

print("\nItems:")

for item in data.get("items", []):
    print(
        "  Description :",
        item.get("description")
    )
    print(
        "  Quantity    :",
        item.get("quantity")
    )
    print(
        "  Unit Price  :",
        item.get("unit_price")
    )
    print(
        "  Amount      :",
        item.get("amount")
    )
    print()

print("Subtotal       :", data.get("subtotal"))
print("Tax Rate       :", data.get("tax_rate"))
print("Tax            :", data.get("tax"))
print("Total          :", data.get("total"))

print("\n========== END ==========\n")