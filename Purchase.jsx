
import { useEffect, useState } from "react";
import axios from "axios";
import {
  ArrowLeft,
  Plus,
  Trash2,
  Save,
  RefreshCw,
  ShoppingCart,
} from "lucide-react";

const API_BASE = "http://127.0.0.1:8000/api";
const SHOP_ID = 1;

function Purchase({ onBack, onPurchaseCreated }) {
  const [suppliers, setSuppliers] = useState([]);
  const [products, setProducts] = useState([]);

  const [supplier, setSupplier] = useState("");
  const [invoiceNumber, setInvoiceNumber] = useState("");
  const [invoiceDate, setInvoiceDate] = useState(
    new Date().toISOString().split("T")[0]
  );
  const [discount, setDiscount] = useState("0");

  const [items, setItems] = useState([
    {
      product: "",
      quantity: "1",
      unit_price: "",
    },
  ]);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      setError("");

      const [supplierResponse, productResponse] = await Promise.all([
        axios.get(`${API_BASE}/suppliers/?shop=${SHOP_ID}`),
        axios.get(`${API_BASE}/products/?shop=${SHOP_ID}`),
      ]);

      setSuppliers(supplierResponse.data);
      setProducts(productResponse.data);
    } catch (err) {
      console.error(err);
      setError("Unable to load suppliers or products.");
    } finally {
      setLoading(false);
    }
  };

  const handleProductChange = (index, productId) => {
    const selectedProduct = products.find(
      (product) => Number(product.id) === Number(productId)
    );

    setItems((currentItems) =>
      currentItems.map((item, itemIndex) =>
        itemIndex === index
          ? {
              ...item,
              product: productId,
              unit_price: selectedProduct
                ? selectedProduct.purchase_price || ""
                : "",
            }
          : item
      )
    );
  };

  const handleItemChange = (index, field, value) => {
    setItems((currentItems) =>
      currentItems.map((item, itemIndex) =>
        itemIndex === index
          ? { ...item, [field]: value }
          : item
      )
    );
  };

  const addItem = () => {
    setItems((currentItems) => [
      ...currentItems,
      {
        product: "",
        quantity: "1",
        unit_price: "",
      },
    ]);
  };

  const removeItem = (index) => {
    if (items.length === 1) {
      return;
    }

    setItems((currentItems) =>
      currentItems.filter((_, itemIndex) => itemIndex !== index)
    );
  };

  const getProduct = (productId) => {
    return products.find(
      (product) => Number(product.id) === Number(productId)
    );
  };

  const getLineAmount = (item) => {
    const quantity = Number(item.quantity) || 0;
    const price = Number(item.unit_price) || 0;

    return quantity * price;
  };

  const getLineGST = (item) => {
    const product = getProduct(item.product);

    const gstRate = Number(product?.gst_rate) || 0;

    return (getLineAmount(item) * gstRate) / 100;
  };

  const subtotal = items.reduce(
    (total, item) => total + getLineAmount(item),
    0
  );

  const taxAmount = items.reduce(
    (total, item) => total + getLineGST(item),
    0
  );

  const discountAmount = Number(discount) || 0;

  const totalAmount =
    subtotal + taxAmount - discountAmount;

  const handleSubmit = async (event) => {
    event.preventDefault();

    setError("");
    setSuccess("");

    if (!supplier) {
      setError("Please select a supplier.");
      return;
    }

    if (!invoiceNumber.trim()) {
      setError("Please enter an invoice number.");
      return;
    }

    if (!invoiceDate) {
      setError("Please select an invoice date.");
      return;
    }

    if (items.length === 0) {
      setError("Please add at least one product.");
      return;
    }

    for (const item of items) {
      if (!item.product) {
        setError("Please select a product for every row.");
        return;
      }

      if (!item.quantity || Number(item.quantity) <= 0) {
        setError("Quantity must be greater than 0.");
        return;
      }

      if (item.unit_price === "" || Number(item.unit_price) < 0) {
        setError("Unit price cannot be negative.");
        return;
      }
    }

    try {
      setSaving(true);

      const payload = {
        shop: SHOP_ID,
        supplier: Number(supplier),
        invoice_number: invoiceNumber.trim(),
        invoice_date: invoiceDate,
        discount: discount || "0.00",
        items: items.map((item) => ({
          product: Number(item.product),
          quantity: item.quantity,
          unit_price: item.unit_price,
        })),
      };

      const response = await axios.post(
        `${API_BASE}/purchases/create/`,
        payload
      );

      console.log("Purchase created:", response.data);

      setSuccess(
        `Purchase ${response.data.invoice_number} created successfully.`
      );

      setSupplier("");
      setInvoiceNumber("");
      setDiscount("0");

      setItems([
        {
          product: "",
          quantity: "1",
          unit_price: "",
        },
      ]);

      if (onPurchaseCreated) {
        onPurchaseCreated(response.data);
      }
    } catch (err) {
      console.error(err);

      const message =
        err.response?.data?.detail ||
        err.response?.data?.error ||
        "Unable to create purchase.";

      setError(
        typeof message === "string"
          ? message
          : JSON.stringify(message)
      );
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="loading-screen">
        <div className="loading-box">
          <RefreshCw size={35} />
          <h2>Loading Purchase</h2>
          <p>Loading suppliers and products...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="purchase-page">
      <div className="topbar">
        <div>
          <button
            type="button"
            className="back-button"
            onClick={onBack}
          >
            <ArrowLeft size={18} />
            Back
          </button>

          <div className="purchase-title">
            <ShoppingCart size={28} />
            <div>
              <h1>New Purchase</h1>
              <p>Record stock purchased from your supplier.</p>
            </div>
          </div>
        </div>
      </div>

      {error && (
        <div className="purchase-message error">
          {error}
        </div>
      )}

      {success && (
        <div className="purchase-message success">
          {success}
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <div className="card purchase-card">
          <div className="card-header">
            <div>
              <h2>Purchase Information</h2>
              <p>Enter supplier and invoice details.</p>
            </div>
          </div>

          <div className="purchase-form-grid">
            <div className="form-group">
              <label>Supplier</label>

              <select
                value={supplier}
                onChange={(event) =>
                  setSupplier(event.target.value)
                }
              >
                <option value="">Select supplier</option>

                {suppliers.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label>Invoice Number</label>

              <input
                type="text"
                value={invoiceNumber}
                onChange={(event) =>
                  setInvoiceNumber(event.target.value)
                }
                placeholder="e.g. INV-1002"
              />
            </div>

            <div className="form-group">
              <label>Invoice Date</label>

              <input
                type="date"
                value={invoiceDate}
                onChange={(event) =>
                  setInvoiceDate(event.target.value)
                }
              />
            </div>

            <div className="form-group">
              <label>Discount</label>

              <input
                type="number"
                min="0"
                step="0.01"
                value={discount}
                onChange={(event) =>
                  setDiscount(event.target.value)
                }
                placeholder="0.00"
              />
            </div>
          </div>
        </div>

        <div className="card purchase-card">
          <div className="card-header">
            <div>
              <h2>Purchase Items</h2>
              <p>Add the products received from the supplier.</p>
            </div>

            <button
              type="button"
              className="add-item-button"
              onClick={addItem}
            >
              <Plus size={18} />
              Add Product
            </button>
          </div>

          <div className="purchase-items-wrapper">
            <table className="purchase-items-table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Quantity</th>
                  <th>Unit Price</th>
                  <th>GST</th>
                  <th>Total</th>
                  <th></th>
                </tr>
              </thead>

              <tbody>
                {items.map((item, index) => {
                  const product = getProduct(item.product);

                  return (
                    <tr key={index}>
                      <td>
                        <select
                          value={item.product}
                          onChange={(event) =>
                            handleProductChange(
                              index,
                              event.target.value
                            )
                          }
                        >
                          <option value="">
                            Select product
                          </option>

                          {products.map((productItem) => (
                            <option
                              key={productItem.id}
                              value={productItem.id}
                            >
                              {productItem.name}
                              {productItem.sku
                                ? ` (${productItem.sku})`
                                : ""}
                            </option>
                          ))}
                        </select>
                      </td>

                      <td>
                        <input
                          type="number"
                          min="0.01"
                          step="0.01"
                          value={item.quantity}
                          onChange={(event) =>
                            handleItemChange(
                              index,
                              "quantity",
                              event.target.value
                            )
                          }
                        />
                      </td>

                      <td>
                        <input
                          type="number"
                          min="0"
                          step="0.01"
                          value={item.unit_price}
                          onChange={(event) =>
                            handleItemChange(
                              index,
                              "unit_price",
                              event.target.value
                            )
                          }
                        />
                      </td>

                      <td>
                        {product
                          ? `${product.gst_rate || 0}%`
                          : "—"}
                      </td>

                      <td className="purchase-line-total">
                        ₹{getLineAmount(item).toFixed(2)}
                      </td>

                      <td>
                        <button
                          type="button"
                          className="delete-item-button"
                          onClick={() =>
                            removeItem(index)
                          }
                          disabled={items.length === 1}
                          title="Remove product"
                        >
                          <Trash2 size={18} />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        <div className="purchase-bottom-grid">
          <div className="card purchase-note-card">
            <h2>Purchase Summary</h2>
            <p>
              Stock will automatically increase after the
              purchase is saved.
            </p>

            <div className="purchase-summary-info">
              <span>Products</span>
              <strong>{items.length}</strong>
            </div>

            <div className="purchase-summary-info">
              <span>Supplier</span>
              <strong>
                {supplier
                  ? suppliers.find(
                      (item) =>
                        Number(item.id) === Number(supplier)
                    )?.name || "Selected"
                  : "Not selected"}
              </strong>
            </div>
          </div>

          <div className="card purchase-total-card">
            <div className="total-row">
              <span>Subtotal</span>
              <strong>₹{subtotal.toFixed(2)}</strong>
            </div>

            <div className="total-row">
              <span>GST</span>
              <strong>₹{taxAmount.toFixed(2)}</strong>
            </div>

            <div className="total-row">
              <span>Discount</span>
              <strong>- ₹{discountAmount.toFixed(2)}</strong>
            </div>

            <div className="total-divider"></div>

            <div className="grand-total-row">
              <span>Total</span>
              <strong>₹{totalAmount.toFixed(2)}</strong>
            </div>

            <button
              type="submit"
              className="save-purchase-button"
              disabled={saving}
            >
              {saving ? (
                <>
                  <RefreshCw size={19} />
                  Saving...
                </>
              ) : (
                <>
                  <Save size={19} />
                  Save Purchase
                </>
              )}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}

export default Purchase;
