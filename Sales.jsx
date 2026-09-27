
import { useEffect, useState } from "react";
import axios from "axios";
import {
  ArrowLeft,
  Plus,
  Trash2,
  Save,
  RefreshCw,
  ShoppingCart,
  Receipt,
} from "lucide-react";

const API_BASE = "http://127.0.0.1:8000/api";
const SHOP_ID = 1;

function Sales({ onBack, onSaleCreated }) {
  const [customers, setCustomers] = useState([]);
  const [products, setProducts] = useState([]);
  const [stock, setStock] = useState([]);

  const [customerId, setCustomerId] = useState("");
  const [invoiceNumber, setInvoiceNumber] = useState("");
  const [saleDate, setSaleDate] = useState(
    new Date().toISOString().split("T")[0]
  );
  const [paymentMethod, setPaymentMethod] = useState("Cash");
  const [discount, setDiscount] = useState("0");

  const [items, setItems] = useState([
    {
      product: "",
      quantity: "1",
      sellingPrice: "0",
      gst: "0",
    },
  ]);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  /* --------------------------------
     LOAD CUSTOMERS + PRODUCTS
  -------------------------------- */

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      setError("");

      const [
            customerResponse,
            productResponse,
            stockResponse,
            ] = await Promise.all([
            axios.get(`${API_BASE}/customers/?shop=${SHOP_ID}`),
            axios.get(`${API_BASE}/products/?shop=${SHOP_ID}`),
            axios.get(`${API_BASE}/stock/?shop=${SHOP_ID}`),
            ]);

      const customerData =
        customerResponse.data.results || customerResponse.data;

      const productData =
        productResponse.data.results || productResponse.data;

      setCustomers(customerData);
      setProducts(productData);
      setStock(stockResponse.data.results || stockResponse.data);

      /*
       * Cash Customer is the default.
       * If your database already contains a Cash Customer,
       * select it automatically.
       */
      const cashCustomer = customerData.find(
        (customer) =>
          customer.name?.trim().toLowerCase() === "walk-in customer"
      );

      if (cashCustomer) {
        setCustomerId(String(cashCustomer.id));
      }

    } catch (err) {
      console.error(err);
      setError("Unable to load customers or products.");
    } finally {
      setLoading(false);
    }
  };

  /* --------------------------------
     PRODUCT ITEM FUNCTIONS
  -------------------------------- */

  const addItem = () => {
    setItems([
      ...items,
      {
        product: "",
        quantity: "1",
        sellingPrice: "0",
        gst: "0",
      },
    ]);
  };

  const removeItem = (index) => {
    if (items.length === 1) return;

    setItems(items.filter((_, itemIndex) => itemIndex !== index));
  };

  const updateItem = (index, field, value) => {
    const updatedItems = [...items];

    updatedItems[index][field] = value;

    /*
     * When product changes, automatically load
     * its selling price and GST.
     */
    if (field === "product") {
      const selectedProduct = products.find(
        (product) => String(product.id) === String(value)
      );

      if (selectedProduct) {
        updatedItems[index].sellingPrice =
          selectedProduct.selling_price ||
          selectedProduct.sellingPrice ||
          "0";

        updatedItems[index].gst =
          selectedProduct.gst_rate ||
          selectedProduct.gst ||
          "0";
      }
    }

    setItems(updatedItems);
  };

  /* --------------------------------
     CALCULATIONS
  -------------------------------- */

  const calculateItemSubtotal = (item) => {
    const quantity = Number(item.quantity) || 0;
    const price = Number(item.sellingPrice) || 0;

    return quantity * price;
  };

  const calculateItemGST = (item) => {
    const subtotal = calculateItemSubtotal(item);
    const gst = Number(item.gst) || 0;

    return (subtotal * gst) / 100;
  };

  const subtotal = items.reduce(
    (total, item) => total + calculateItemSubtotal(item),
    0
  );

  const totalGST = items.reduce(
    (total, item) => total + calculateItemGST(item),
    0
  );

  const discountAmount = Number(discount) || 0;

  const grandTotal = Math.max(
    0,
    subtotal + totalGST - discountAmount
  );

  /* --------------------------------
     SAVE SALE
  -------------------------------- */

  const handleSaveSale = async () => {
    setMessage("");
    setError("");

    if (!customerId) {
      setError("Please select a customer.");
      return;
    }

    if (!invoiceNumber.trim()) {
      setError("Please enter invoice number.");
      return;
    }

    if (items.length === 0) {
      setError("Please add at least one product.");
      return;
    }

    const invalidItem = items.find(
      (item) =>
        !item.product ||
        Number(item.quantity) <= 0 ||
        Number(item.sellingPrice) < 0
    );

    if (invalidItem) {
      setError("Please complete all product details correctly.");
      return;
    }
    // Check available stock before saving
        for (const item of items) {
        const productStock = stock.find(
            (s) => String(s.product) === String(item.product)
        );

        const available = productStock
            ? Number(productStock.available_quantity)
            : 0;

        const requested = Number(item.quantity);

        const productName =
            products.find(
            (p) => String(p.id) === String(item.product)
            )?.name || "Selected product";

        if (requested > available) {
        const errorMessage =
            `${productName}: Insufficient stock. Available: ${available}, Requested: ${requested}`;

        setError(errorMessage);
        return;
        
        }
        }

    try {
      setSaving(true);

      const payload = {
        shop: SHOP_ID,
        customer: Number(customerId),
        invoice_number: invoiceNumber,
        sale_date: saleDate,
        subtotal: subtotal.toFixed(2),
        tax_amount: totalGST.toFixed(2),
        discount: discountAmount.toFixed(2),
        total_amount: grandTotal.toFixed(2),
        payment_method: paymentMethod,
        status: "completed",

        items: items.map((item) => ({
          product: Number(item.product),
          quantity: Number(item.quantity),
          unit_price: Number(item.sellingPrice),
          gst_rate: Number(item.gst),
          discount: 0,
          total: (
            calculateItemSubtotal(item) +
            calculateItemGST(item)
          ).toFixed(2),
        })),
      };

      await axios.post(
        `${API_BASE}/sales/create/`,
        payload
      );

      setMessage(
        `Sale ${invoiceNumber} created successfully.`
      );

      setInvoiceNumber("");
      setDiscount("0");

      setItems([
        {
          product: "",
          quantity: "1",
          sellingPrice: "0",
          gst: "0",
        },
      ]);

      if (onSaleCreated) {
        onSaleCreated();
      }

    } catch (err) {
      console.error(err);
      console.log("SALE ERROR STATUS:", err.response?.status);
      console.log("SALE ERROR DATA:", err.response?.data);

      const backendMessage =
        err.response?.data?.detail ||
        err.response?.data?.error ||
        "Unable to save sale.";

      setError(
        typeof backendMessage === "string"
          ? backendMessage
          : "Unable to save sale."
      );

    } finally {
      setSaving(false);
    }
  };

  /* --------------------------------
     LOADING
  -------------------------------- */

  if (loading) {
    return (
      <div className="loading-screen">
        <div className="loading-box">
          <RefreshCw size={38} />
          <h2>Loading Sales</h2>
          <p>Loading customers and products...</p>
        </div>
      </div>
    );
  }

  /* --------------------------------
     PAGE
  -------------------------------- */

  return (
    <div className="sales-page">

      {/* Header */}

      <div className="topbar">

        <div>

          <button
            className="back-button"
            onClick={onBack}
          >
            <ArrowLeft size={18} />
            Back
          </button>

          <div className="sales-title">

            <ShoppingCart size={48} />

            <div>
              <h1>New Sale</h1>
              <p>
                Create a customer sale and update stock
              </p>
            </div>

          </div>

        </div>

      </div>

      {/* Messages */}

      {error && (
        <div className="sales-message error">
          {error}
        </div>
      )}

      {message && (
        <div className="sales-message success">
          {message}
        </div>
      )}

      {/* Sale Information */}

      <div className="card sales-card">

        <div className="card-header">

          <div>
            <h2>Sale Information</h2>
            <p>
              Enter customer and billing information
            </p>
          </div>

          <Receipt size={22} />

        </div>

        <div className="sales-form-grid">

          {/* Customer */}

          <div className="form-group">

            <label>Customer</label>

            <select
              value={customerId}
              onChange={(e) =>
                setCustomerId(e.target.value)
              }
            >

              <option value="">
                Select Customer
              </option>

              {customers.map((customer) => (
                <option
                  key={customer.id}
                  value={customer.id}
                >
                  {customer.name}
                </option>
              ))}

            </select>

          </div>

          {/* Invoice */}

          <div className="form-group">

            <label>Invoice Number</label>

            <input
              type="text"
              value={invoiceNumber}
              placeholder="INV-1001"
              onChange={(e) =>
                setInvoiceNumber(e.target.value)
              }
            />

          </div>

          {/* Date */}

          <div className="form-group">

            <label>Sale Date</label>

            <input
              type="date"
              value={saleDate}
              onChange={(e) =>
                setSaleDate(e.target.value)
              }
            />

          </div>

          {/* Payment */}

          <div className="form-group">

            <label>Payment Method</label>

            <select
              value={paymentMethod}
              onChange={(e) =>
                setPaymentMethod(e.target.value)
              }
            >
              <option value="Cash">Cash</option>
              <option value="UPI">UPI</option>
              <option value="Card">Card</option>
              <option value="Credit">Credit</option>
            </select>

          </div>

          {/* Discount */}

          <div className="form-group">

            <label>Discount</label>

            <input
              type="number"
              min="0"
              step="0.01"
              value={discount}
              onChange={(e) =>
                setDiscount(e.target.value)
              }
            />

          </div>

        </div>

      </div>

      {/* Products */}

      <div className="card sales-card">

        <div className="card-header">

          <div>
            <h2>Sale Items</h2>
            <p>
              Add products to this sale
            </p>
          </div>

          <button
            className="add-item-button"
            onClick={addItem}
          >
            <Plus size={17} />
            Add Product
          </button>

        </div>

        <div className="sales-items-wrapper">

          <table className="sales-items-table">

            <thead>

              <tr>
                <th>Product</th>
                <th>Quantity</th>
                <th>Selling Price</th>
                <th>GST %</th>
                <th>Total</th>
                <th></th>
              </tr>

            </thead>

            <tbody>

              {items.map((item, index) => (

                <tr key={index}>

                  <td>

                    <select
                      value={item.product}
                      onChange={(e) =>
                        updateItem(
                          index,
                          "product",
                          e.target.value
                        )
                      }
                    >

                      <option value="">
                        Select Product
                      </option>

                      {products.map((product) => (
                        <option
                          key={product.id}
                          value={product.id}
                        >
                          {product.name}
                        </option>
                      ))}

                    </select>
                    {item.product && (() => {
                    const productStock = stock.find(
                        (s) => String(s.product) === String(item.product)
                    );

                    const available = productStock
                        ? Number(productStock.available_quantity)
                        : 0;

                    const requested = Number(item.quantity) || 0;

                    if (available <= 0) {
                        return (
                        <p style={{ color: "#dc2626", fontWeight: 600 }}>
                            ⚠ Out of Stock
                        </p>
                        );
                    }

                    if (requested > available) {
                        return (
                        <p style={{ color: "#dc2626", fontWeight: 600 }}>
                            ⚠ Insufficient Stock — Available: {available}
                        </p>
                        );
                    }

                    return (
                        <p style={{ color: "#16a34a", fontSize: "13px" }}>
                        Available: {available}
                        </p>
                    );
                    })()}
                  </td>

                  <td>

                    <input
                      type="number"
                      min="0.01"
                      step="0.01"
                      value={item.quantity}
                      onChange={(e) =>
                        updateItem(
                          index,
                          "quantity",
                          e.target.value
                        )
                      }
                    />

                  </td>

                  <td>

                    <input
                      type="number"
                      min="0"
                      step="0.01"
                      value={item.sellingPrice}
                      onChange={(e) =>
                        updateItem(
                          index,
                          "sellingPrice",
                          e.target.value
                        )
                      }
                    />

                  </td>

                  <td>

                    <input
                      type="number"
                      min="0"
                      step="0.01"
                      value={item.gst}
                      onChange={(e) =>
                        updateItem(
                          index,
                          "gst",
                          e.target.value
                        )
                      }
                    />

                  </td>

                  <td className="sale-line-total">

                    ₹
                    {(
                      calculateItemSubtotal(item) +
                      calculateItemGST(item)
                    ).toFixed(2)}

                  </td>

                  <td>

                    <button
                      className="delete-item-button"
                      onClick={() =>
                        removeItem(index)
                      }
                      disabled={items.length === 1}
                    >
                      <Trash2 size={17} />
                    </button>
                

                  </td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

      </div>

      {/* Bottom */}

      <div className="sales-bottom-grid">

        <div className="card sales-note-card">

          <h2>Sale Summary</h2>

          <p>
            Review the sale before saving it.
          </p>

          <div className="sales-summary-info">
            <span>Products</span>
            <strong>{items.length}</strong>
          </div>

          <div className="sales-summary-info">
            <span>Payment</span>
            <strong>{paymentMethod}</strong>
          </div>

          <div className="sales-summary-info">
            <span>Customer</span>
            <strong>
              {customers.find(
                (customer) =>
                  String(customer.id) ===
                  String(customerId)
              )?.name || "Cash Customer"}
            </strong>
          </div>

        </div>

        <div className="card sales-total-card">

          <div className="total-row">
            <span>Subtotal</span>
            <strong>
              ₹{subtotal.toFixed(2)}
            </strong>
          </div>

          <div className="total-row">
            <span>GST</span>
            <strong>
              ₹{totalGST.toFixed(2)}
            </strong>
          </div>

          <div className="total-row">
            <span>Discount</span>
            <strong>
              ₹{discountAmount.toFixed(2)}
            </strong>
          </div>

          <div className="total-divider"></div>

          <div className="grand-total-row">
            <span>Grand Total</span>
            <strong>
              ₹{grandTotal.toFixed(2)}
            </strong>
          </div>

          <button
            className="save-sale-button"
            onClick={() => {
            alert("SAVE SALE BUTTON CLICKED");
            handleSaveSale();
            }}
            disabled={saving}
            >
            {saving ? (
              <>
                <RefreshCw size={18} />
                Saving...
              </>
            ) : (
              <>
                <Save size={18} />
                Save Sale
              </>
            )}
          </button>

        </div>

      </div>

    </div>
  );
}

export default Sales;

