
import { useEffect, useState } from "react";
import axios from "axios";
import {
  Users,
  Search,
  Plus,
  RefreshCw,
  Pencil,
  X,
  Save,
  Trash2,
} from "lucide-react";
import "./App.css";

const API_BASE = "http://127.0.0.1:8000/api";

export default function Customers({ onAddCustomer }) {
  const [customers, setCustomers] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const [editingCustomer, setEditingCustomer] = useState(null);
  const [saving, setSaving] = useState(false);
  const [deletingCustomer, setDeletingCustomer] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const [formData, setFormData] = useState({
    name: "",
    phone: "",
    email: "",
    address: "",
    gst_number: "",
  });

  const loadCustomers = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await axios.get(
        `${API_BASE}/customers/`
      );

      const data = response.data;
      const customerList = Array.isArray(data)
        ? data
        : data.results || data.data || [];

      setCustomers(
        customerList.filter(
          (customer) => Number(customer.shop) === 1
        )
      );
    } catch (err) {
      console.error(err);
      setError("Unable to load customers.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCustomers();
  }, []);

  const handleEdit = (customer) => {
    setEditingCustomer(customer);
    setMessage("");
    setError("");

    setFormData({
      name: customer.name || "",
      phone: customer.phone || "",
      email: customer.email || "",
      address: customer.address || "",
      gst_number: customer.gst_number || "",
    });
  };

  const handleChange = (e) => {
    const { name, value } = e.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleUpdate = async (e) => {
    e.preventDefault();

    if (!editingCustomer) return;

    if (!formData.name.trim()) {
      setError("Customer name is required.");
      return;
    }

    if (!formData.phone.trim()) {
      setError("Phone number is required.");
      return;
    }

    setSaving(true);
    setError("");
    setMessage("");

    try {
      const payload = {
        name: formData.name.trim(),
        phone: formData.phone.trim(),
        email: formData.email.trim() || null,
        address: formData.address.trim() || null,
        gst_number: formData.gst_number.trim() || null,
      };

      await axios.patch(
        `${API_BASE}/customers/${editingCustomer.id}/`,
        payload
      );

      setEditingCustomer(null);
      await loadCustomers();
      setMessage("Customer updated successfully!");
    } catch (err) {
      console.error("Customer update error:", err);

      const details = err.response?.data;

      setError(
        details
          ? typeof details === "string"
            ? details
            : JSON.stringify(details)
          : "Unable to update customer. Check your Django server."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
  if (!deletingCustomer || deleting) return;

  setDeleting(true);
  setError("");
  setMessage("");

  try {
    await axios.delete(
      `${API_BASE}/customers/${deletingCustomer.id}/`
    );

    setDeletingCustomer(null);
    await loadCustomers();

    setMessage("Customer deleted successfully!");
  } catch (err) {
    console.error("Delete customer error:", err);

    const details = err.response?.data;

    setError(
      details
        ? typeof details === "string"
          ? details
          : JSON.stringify(details)
        : "Unable to delete customer. Check your Django server."
    );
  } finally {
    setDeleting(false);
  }
};

  const filteredCustomers = customers.filter((customer) => {
    const keyword = search.toLowerCase();

    return (
      customer.name?.toLowerCase().includes(keyword) ||
      customer.phone?.includes(keyword) ||
      customer.email?.toLowerCase().includes(keyword)
    );
  });

  return (
    <div className="customers-page">
      <div className="customers-header">
        <div>
          <h1>
            <Users size={27} />
            Customers
          </h1>
          <p>Manage your shop customers</p>
        </div>

        <button
          className="customer-add-btn"
          onClick={onAddCustomer}
        >
          <Plus size={18} />
          Add Customer
        </button>
      </div>

      {message && (
        <div className="customer-success">{message}</div>
      )}

      {error && !editingCustomer && (
        <div className="customer-error">{error}</div>
      )}

      <div className="customers-card">
        <div className="customers-toolbar">
          <div className="customer-search">
            <Search size={19} />
            <input
              type="text"
              placeholder="Search by name, phone or email..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <button
            className="customer-refresh"
            onClick={loadCustomers}
            disabled={loading}
            title="Refresh customers"
          >
            <RefreshCw size={19} />
          </button>
        </div>

        {loading ? (
          <p className="customer-empty">Loading customers...</p>
        ) : filteredCustomers.length === 0 ? (
          <p className="customer-empty">No customers found.</p>
        ) : (
          <div className="customers-table-wrap">
            <table className="customers-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Phone</th>
                  <th>Email</th>
                  <th>Address</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {filteredCustomers.map((customer) => (
                  <tr key={customer.id}>
                    <td>
                      <strong>{customer.name}</strong>
                    </td>
                    <td>{customer.phone || "—"}</td>
                    <td>{customer.email || "—"}</td>
                    <td>{customer.address || "—"}</td>
                    <td>
                      <button
                        className="customer-edit-btn"
                        onClick={() => handleEdit(customer)}
                      >
                        <Pencil size={15} />
                        Edit
                      </button>

                      <button
                        type="button"
                     className="customer-delete-btn"
                    onClick={() => {
                    setDeletingCustomer(customer);
                    setError("");
                    setMessage("");
                    }}
                    disabled={customer.name === "Walk-in Customer"}
                    title={
                    customer.name === "Walk-in Customer"
                    ? "Default customer cannot be deleted"
                    : "Delete customer"
                    }
                    >
                    <Trash2 size={15} />
                         Delete
                    </button>
  
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="customers-footer">
          Showing {filteredCustomers.length} of {customers.length} customers
        </div>
      </div>

      {editingCustomer && (
        <div className="customer-modal-overlay">
          <div
            className="customer-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="edit-customer-title"
          >
            <div className="customer-modal-header">
              <div>
                <h2 id="edit-customer-title">Edit Customer</h2>
                <p>Update customer information</p>
              </div>

              <button
                type="button"
                className="customer-close-btn"
                onClick={() => {
                  setEditingCustomer(null);
                  setError("");
                }}
                disabled={saving}
                aria-label="Close"
              >
                <X size={21} />
              </button>
            </div>

            <form onSubmit={handleUpdate}>
              <div className="customer-modal-body">
                <label>
                  Customer Name *
                  <input
                    type="text"
                    name="name"
                    value={formData.name}
                    onChange={handleChange}
                    required
                  />
                </label>

                <label>
                  Phone Number *
                  <input
                    type="tel"
                    name="phone"
                    value={formData.phone}
                    onChange={handleChange}
                    required
                  />
                </label>

                <label>
                  Email
                  <input
                    type="email"
                    name="email"
                    value={formData.email}
                    onChange={handleChange}
                  />
                </label>

                <label>
                  GST Number
                  <input
                    type="text"
                    name="gst_number"
                    value={formData.gst_number}
                    onChange={handleChange}
                  />
                </label>

                <label>
                  Address
                  <textarea
                    name="address"
                    rows="3"
                    value={formData.address}
                    onChange={handleChange}
                  />
                </label>

                {error && (
                  <div className="customer-error">{error}</div>
                )}
              </div>

              <div className="customer-modal-footer">
                <button
                  type="button"
                  className="customer-cancel-btn"
                  onClick={() => {
                    setEditingCustomer(null);
                    setError("");
                  }}
                  disabled={saving}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="customer-save-btn"
                  disabled={saving}
                >
                  <Save size={17} />
                  {saving ? "Saving..." : "Save Changes"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}


      {/* DELETE CUSTOMER CONFIRMATION */}

      {deletingCustomer && (
        <div className="customer-modal-overlay">
          <div
            className="customer-delete-modal"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="delete-customer-title"
          >
            <div className="customer-delete-icon">
              <Trash2 size={27} />
            </div>

            <h2 id="delete-customer-title">
              Delete Customer?
            </h2>

            <p>
              Are you sure you want to delete{" "}
              <strong>{deletingCustomer.name}</strong>?
            </p>

            <p className="customer-delete-warning">
              This action cannot be undone.
            </p>

            {error && (
              <div className="customer-error">
                {error}
              </div>
            )}

            <div className="customer-delete-actions">
              <button
                type="button"
                className="customer-cancel-btn"
                disabled={deleting}
                onClick={() => {
                  setDeletingCustomer(null);
                  setError("");
                }}
              >
                Cancel
              </button>

              <button
                type="button"
                className="customer-confirm-delete"
                disabled={deleting}
                onClick={handleDelete}
              >
                <Trash2 size={17} />
                {deleting ? "Deleting..." : "Yes, Delete"}
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
    