
import { useEffect, useState } from "react";
import axios from "axios";
import { Search, RefreshCw, Plus, Receipt } from "lucide-react";

const API_BASE = "http://127.0.0.1:8000/api";

function PurchaseList({ onNewPurchase }) {
  const [purchases, setPurchases] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedPurchase, setSelectedPurchase] = useState(null);
  const [products, setProducts] = useState([]);

  const loadPurchases = async () => {
    try {
      setLoading(true);
      setError("");

      const [purchaseResponse, supplierResponse, productResponse] =
                await Promise.all([
                    axios.get(`${API_BASE}/purchases/?shop=1`),
                    axios.get(`${API_BASE}/suppliers/?shop=1`),
                    axios.get(`${API_BASE}/products/?shop=1`),
                ]);

                setPurchases(
                purchaseResponse.data.results || purchaseResponse.data
                );

                setSuppliers(
                supplierResponse.data.results || supplierResponse.data
                );

                setProducts(
                productResponse.data.results || productResponse.data
                );
    } catch (err) {
      console.error("Purchase history error:", err);
      setError("Unable to load purchase history.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPurchases();
  }, []);

  const filteredPurchases = purchases.filter((purchase) =>
    purchase.invoice_number
      ?.toLowerCase()
      .includes(search.toLowerCase())
  );
  const viewInvoice = (purchaseId) => {
  const purchase = purchases.find(
    (item) => item.id === purchaseId
  );
setSelectedPurchase(purchase || null);

  console.log("Selected purchase:", purchase);
};
  return (
    <div className="sales-list-page">
      <div className="sales-list-header">
        <div>
          <h1>Purchase Management</h1>
          <p>View and manage your purchase invoices</p>
        </div>

        <button onClick={onNewPurchase}>
          <Plus size={18} /> New Purchase
        </button>
      </div>

      <div className="sales-list-toolbar">
        <div className="sales-search">
          <Search size={18} />
          <input
            placeholder="Search invoice number..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <button
          onClick={loadPurchases}
          disabled={loading}
        >
          <RefreshCw size={18} /> Refresh
        </button>
      </div>

      {error && (
        <p style={{ color: "red" }}>{error}</p>
      )}

      {loading ? (
        <p>Loading purchases...</p>
      ) : (
        <div className="card">
          <table className="sales-items-table">
            <thead>
              <tr>
                <th>Invoice</th>
                <th>Date</th>
                <th>Supplier</th>
                <th>Items</th>
                <th>Total</th>
                <th>Status</th>
                <th>Invoice</th>
              </tr>
            </thead>

            <tbody>
              {filteredPurchases.map((purchase) => (
                <tr key={purchase.id}>
                  <td>{purchase.invoice_number}</td>
                  <td>{purchase.invoice_date}</td>

                  <td>
                    {suppliers.find(
                      (supplier) =>
                        String(supplier.id) ===
                        String(purchase.supplier)
                    )?.name || `Supplier #${purchase.supplier}`}
                  </td>

                  <td>{purchase.items?.length || 0}</td>

                  <td>
                    ₹{Number(
                      purchase.total_amount
                    ).toFixed(2)}
                  </td>

                  <td>{purchase.status}</td>
                  <td>
                <button
                    type="button"
                    onClick={() => viewInvoice(purchase.id)}
                    style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "6px",
                    cursor: "pointer",
                    }}
                >
                    <Receipt size={18} />
                    View
                </button>
                </td>
                </tr>
              ))}

              {filteredPurchases.length === 0 && (
                <tr>
                  <td colSpan="6">
                    No purchases found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
      
{/* Purchase Invoice Popup */}
{selectedPurchase && (
  <div
    className="purchase-invoice-overlay"
    style={{
      position: "fixed",
      inset: 0,
      background: "rgba(0, 0, 0, 0.6)",
      display: "flex",
      justifyContent: "center",
      alignItems: "center",
      zIndex: 9999,
      padding: "20px",
    }}
  >
    <div
        className="purchase-invoice"
      style={{
        background: "#fff",
        color: "#222",
        padding: "25px",
        borderRadius: "12px",
        width: "100%",
        maxWidth: "750px",
        maxHeight: "90vh",
        overflowY: "auto",
        boxSizing: "border-box",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "15px",
        }}
      >
        <h2>
          Purchase Invoice #{selectedPurchase.invoice_number}
        </h2>

        <button
          type="button"
          className="purchase-invoice-close"
          onClick={() => setSelectedPurchase(null)}
        >
          Close ✕
        </button>
      </div>

      <hr />

      <h3>Supplier Details</h3>
      {(() => {
        const supplier = suppliers.find(
          (item) =>
            String(item.id) ===
            String(selectedPurchase.supplier)
        );

        return (
          <>
            <p>Name: {supplier?.name || "Unknown Supplier"}</p>
            <p>Phone: {supplier?.phone || "N/A"}</p>
            <p>Email: {supplier?.email || "N/A"}</p>
            <p>Address: {supplier?.address || "N/A"}</p>
          </>
        );
      })()}

      <hr />

      <p>
        <strong>Invoice Date:</strong>{" "}
        {selectedPurchase.invoice_date}
      </p>
      <p>
        <strong>Status:</strong> {selectedPurchase.status}
      </p>

      <h3>Purchased Items</h3>

      <div style={{ overflowX: "auto" }}>
        <table
          style={{
            width: "100%",
            borderCollapse: "collapse",
            textAlign: "left",
          }}
        >
          <thead>
            <tr>
              <th>Product</th>
              <th>Qty</th>
              <th>Unit Price</th>
              <th>GST</th>
              <th>Total</th>
            </tr>
          </thead>

          <tbody>
            {selectedPurchase.items?.map((item) => {
              const product = products.find(
                (p) =>
                  String(p.id) === String(item.product)
              );

              return (
                <tr key={item.id}>
                  <td>{product?.name || `Product #${item.product}`}</td>
                  <td>{item.quantity}</td>
                  <td>₹{Number(item.unit_price).toFixed(2)}</td>
                  <td>{item.gst_rate}%</td>
                  <td>₹{Number(item.total).toFixed(2)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <hr />

      <div style={{ textAlign: "right" }}>
        <p>
          Subtotal: ₹
          {Number(selectedPurchase.subtotal).toFixed(2)}
        </p>
        <p>
          GST: ₹
          {Number(selectedPurchase.tax_amount).toFixed(2)}
        </p>
        <p>
          Discount: ₹
          {Number(selectedPurchase.discount).toFixed(2)}
        </p>
        <h2>
          Grand Total: ₹
          {Number(selectedPurchase.total_amount).toFixed(2)}
        </h2>
        
<div
  style={{
    display: "flex",
    justifyContent: "flex-end",
    gap: "10px",
    marginTop: "24px",
  }}
>
  <button
    type="button"
    className="purchase-invoice-print"
    onClick={() => window.print()}
  >
    Print Invoice
  </button>
</div>
      </div>
    </div>
  </div>
)}
    </div>
  );
}

export default PurchaseList;