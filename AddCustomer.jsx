import { useState } from "react";
import axios from "axios";
import { Users, ArrowLeft, Save } from "lucide-react";
import "./App.css";

const API_BASE = "http://127.0.0.1:8000/api";

function AddCustomer({ onBack, onCustomerAdded }) {
  const [formData, setFormData] = useState({
    name: "",
    phone: "",
    email: "",
    address: "",
  });

  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  };

  const handleSubmit = async (e) => {
  e.preventDefault();

  setMessage("");
  setError("");

  if (!formData.name.trim()) {
    setError("Customer name is required.");
    return;
  }

  if (!formData.phone.trim()) {
    setError("Phone number is required.");
    return;
  }

  try {
    setSaving(true);

    const customerData = {
      shop: 1,
      name: formData.name.trim(),
      phone: formData.phone.trim(),
      email: formData.email.trim() || null,
      address: formData.address.trim() || null,
      gst_number: null,
    };

    console.log("Sending customer:", customerData);

    const response = await axios.post(
      `${API_BASE}/customers/`,
      customerData
    );

    console.log("Customer API response:", response.data);

    // Only show success after Django returns successfully
    setMessage("Customer added successfully!");

    setFormData({
      name: "",
      phone: "",
      email: "",
      address: "",
    });

    // Give user time to see success message
    setTimeout(() => {
      if (onCustomerAdded) {
        onCustomerAdded();
      }
    }, 1200);

  } catch (err) {
    console.error("Customer creation error:", err);

    if (err.response) {
      console.error("Status:", err.response.status);
      console.error("Response:", err.response.data);

      setError(
        typeof err.response.data === "object"
          ? JSON.stringify(err.response.data)
          : err.response.data
      );
    } else {
      setError("Unable to connect to Django server.");
    }
  } finally {
    setSaving(false);
  }
};
  return (
    <div className="add-product-page">
      <div className="page-header">
        <div className="page-header-left">
          <div className="page-header-icon">
            <Users size={24} />
          </div>

          <div>
            <h1>Add Customer</h1>
            <p>Create a new customer for your shop</p>
          </div>
        </div>

        <button className="back-button" onClick={onBack}>
          <ArrowLeft size={18} />
          Back
        </button>
      </div>

      <div className="add-product-card">
        <form onSubmit={handleSubmit}>
          <div className="form-grid">

            <div className="form-group">
              <label>Customer Name *</label>
              <input
                type="text"
                name="name"
                placeholder="Enter customer name"
                value={formData.name}
                onChange={handleChange}
              />
            </div>

            <div className="form-group">
              <label>Phone Number *</label>
              <input
                type="text"
                name="phone"
                placeholder="Enter phone number"
                value={formData.phone}
                onChange={handleChange}
              />
            </div>

            <div className="form-group">
              <label>Email</label>
              <input
                type="email"
                name="email"
                placeholder="Enter email address"
                value={formData.email}
                onChange={handleChange}
              />
            </div>

            <div className="form-group full-width">
              <label>Address</label>
              <textarea
                name="address"
                placeholder="Enter customer address"
                value={formData.address}
                onChange={handleChange}
                rows="4"
              />
            </div>

          </div>

          {error && (
            <div className="form-error">
              {error}
            </div>
          )}

          {message && (
            <div className="form-success">
              {message}
            </div>
          )}

          <div className="form-actions">
            <button
              type="button"
              className="cancel-button"
              onClick={onBack}
            >
              Cancel
            </button>

            <button
              type="submit"
              className="save-product-button"
              disabled={saving}
            >
              <Save size={18} />
              {saving ? "Saving..." : "Save Customer"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default AddCustomer;