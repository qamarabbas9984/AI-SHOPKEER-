
import { useEffect, useState } from "react";
import axios from "axios";
import { Search, RefreshCw, Plus, Receipt } from "lucide-react";

const API_BASE = "http://127.0.0.1:8000/api";

function SalesList({ onNewSale }) {
  const [sales, setSales] = useState([]);
  const [selectedInvoice, setSelectedInvoice] = useState(null);
  const [invoiceLoading, setInvoiceLoading] = useState(false);
  const [invoiceError, setInvoiceError] = useState("");
  const [customers, setCustomers] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadSales = async () => {
    try {
      setLoading(true);
      setError("");

      const [salesResponse, customersResponse] = await Promise.all([
        axios.get(`${API_BASE}/sales/?shop=1`),
        axios.get(`${API_BASE}/customers/?shop=1`),
        ]);

        setSales(salesResponse.data.results || salesResponse.data);
        setCustomers(
        customersResponse.data.results || customersResponse.data
        );
    } catch (err) {
      console.error(err);
      setError("Unable to load sales.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSales();
  }, []);

  const filteredSales = sales.filter((sale) =>
    sale.invoice_number
      ?.toLowerCase()
      .includes(search.toLowerCase())
  );
  const viewInvoice = async (saleId) => {
  try {
    setInvoiceLoading(true);
    setInvoiceError("");
    setSelectedInvoice(null);

    const response = await axios.get(
      `${API_BASE}/sales/${saleId}/invoice/`
    );

    setSelectedInvoice(response.data);
  } catch (err) {
    console.error("Invoice error:", err);
    setInvoiceError("Unable to load invoice details.");
  } finally {
    setInvoiceLoading(false);
  }
};

  return (
    <div className="sales-list-page">
      <div className="sales-list-header">
        <div>
          <h1>Sales Management</h1>
          <p>View and manage your sales invoices</p>
        </div>

        <button onClick={onNewSale}>
          <Plus size={18} /> New Sale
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

        <button onClick={loadSales} disabled={loading}>
          <RefreshCw size={18} /> Refresh
        </button>
      </div>

      {error && <p style={{ color: "red" }}>{error}</p>}

      {loading ? (
        <p>Loading sales...</p>
      ) : (
        <div className="card">
          <table className="sales-items-table">
            <thead>
              <tr>
                <th>Invoice</th>
                <th>Date</th>
                <th>Customer</th>
                <th>Items</th>
                <th>Total</th>
                <th>Status</th>
                <th>Invoice</th>
              </tr>
            </thead>

            <tbody>
              {filteredSales.map((sale) => (
                <tr key={sale.id}>
                  <td>{sale.invoice_number}</td>
                  <td>{sale.sale_date}</td>
                  <td>
                    {customers.find(
                        (customer) =>
                        String(customer.id) === String(sale.customer)
                    )?.name || "Walk-in Customer"}
                    </td>
                  <td>{sale.items?.length || 0}</td>
                  <td>₹{Number(sale.total_amount).toFixed(2)}</td>
                  <td>{sale.status}</td>
                  <td>
                    <div
                    style={{
                        display: "flex",
                        alignItems: "center",
                        gap: "10px",
                    }}
                    >
                    <button
                    type="button"
                    onClick={() => viewInvoice(sale.id)}
                    disabled={invoiceLoading}
                    style={{
                        display: "flex",
                        alignItems: "center",
                        gap: "5px",
                        cursor: "pointer",
                    }}
                    >
                    <Receipt size={18} />
                    View
                    </button>

                    <a
                        href={`${API_BASE}/sales/${sale.id}/invoice/print/`}
                        target="_blank"
                        rel="noreferrer"
                    >
                        <Receipt size={18} />
                        Print
                    </a>
                    </div>
                  </td>
                </tr>
              ))}

              {filteredSales.length === 0 && (
                <tr>
                  <td colSpan="7">No sales found.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

     {/* Invoice loading and error messages */}
{invoiceLoading && (
  <p>Loading invoice...</p>
)}

{invoiceError && (
  <p style={{ color: "red" }}>{invoiceError}</p>
)}

{/* Invoice Details Popup */}
{selectedInvoice && (
  <div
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
      style={{
        background: "#fff",
        color: "#222",
        padding: "25px",
        borderRadius: "12px",
        width: "100%",
        maxWidth: "750px",
        maxHeight: "90vh",
        overflowY: "auto",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <h2>Invoice #{selectedInvoice.invoice_number}</h2>

        <button
          type="button"
          onClick={() => setSelectedInvoice(null)}
        >
          Close ✕
        </button>
      </div>

      <hr />

      <h3>{selectedInvoice.shop_name}</h3>
      <p>{selectedInvoice.shop_address}</p>
      <p>
        {selectedInvoice.shop_city},{" "}
        {selectedInvoice.shop_state}
      </p>
      <p>Phone: {selectedInvoice.shop_phone}</p>
      <p>GSTIN: {selectedInvoice.shop_gst_number || "N/A"}</p>

      <hr />

      <h3>Customer Details</h3>
      <p>Name: {selectedInvoice.customer_name}</p>
      <p>Phone: {selectedInvoice.customer_phone || "N/A"}</p>
      <p>Date: {selectedInvoice.sale_date}</p>
      <p>Status: {selectedInvoice.status}</p>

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
              <th>Price</th>
              <th>GST</th>
              <th>Total</th>
            </tr>
          </thead>

          <tbody>
            {selectedInvoice.items?.map((item) => (
              <tr key={item.id}>
                <td>{item.product_name}</td>
                <td>{item.quantity}</td>
                <td>₹{Number(item.unit_price).toFixed(2)}</td>
                <td>{item.gst_rate}%</td>
                <td>₹{Number(item.total).toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <hr />

      <div style={{ textAlign: "right" }}>
        <p>Subtotal: ₹{Number(selectedInvoice.subtotal).toFixed(2)}</p>
        <p>GST: ₹{Number(selectedInvoice.tax_amount).toFixed(2)}</p>
        <p>Discount: ₹{Number(selectedInvoice.discount).toFixed(2)}</p>

        <h2>
          Grand Total: ₹
          {Number(selectedInvoice.total_amount).toFixed(2)}
        </h2>
      </div>

      <div style={{ textAlign: "right", marginTop: "20px" }}>
        <a
          href={`${API_BASE}/sales/${selectedInvoice.id}/invoice/print/`}
          target="_blank"
          rel="noreferrer"
        >
          Print Invoice
        </a>
      </div>
    </div>
  </div>
    )} 
    </div>
  );
}

export default SalesList;