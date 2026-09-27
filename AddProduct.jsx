import { useState } from "react";
import axios from "axios";
import { Save, ArrowLeft } from "lucide-react";

const API_BASE = "http://127.0.0.1:8000/api";

function AddProduct({ onBack, onProductAdded }) {
  const [formData, setFormData] = useState({
    name: "",
    sku: "",
    barcode: "",
    unit: "piece",
    purchase_price: "",
    selling_price: "",
    gst_rate: "18",
    minimum_stock: "",
    category: "1",
  });

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    setError("");
    setSuccess("");

    if (!formData.name.trim()) {
      setError("Product name is required.");
      return;
    }

    if (!formData.purchase_price || !formData.selling_price) {
      setError("Purchase price and selling price are required.");
      return;
    }

    if (!formData.minimum_stock) {
      setError("Minimum stock is required.");
      return;
    }

    try {
      setSaving(true);

      const payload = {
        shop: 1,
        category: Number(formData.category),
        name: formData.name.trim(),
        sku: formData.sku.trim(),
        barcode: formData.barcode.trim(),
        unit: formData.unit,
        purchase_price: formData.purchase_price,
        selling_price: formData.selling_price,
        gst_rate: formData.gst_rate || "0",
        minimum_stock: formData.minimum_stock,
      };

      await axios.post(`${API_BASE}/products/`, payload);

      setSuccess("Product added successfully.");

      setFormData({
        name: "",
        sku: "",
        barcode: "",
        unit: "piece",
        purchase_price: "",
        selling_price: "",
        gst_rate: "18",
        minimum_stock: "",
        category: "1",
      });

      if (onProductAdded) {
        onProductAdded();
      }
    } catch (err) {
      console.error(err);

      if (err.response?.data) {
        setError(JSON.stringify(err.response.data));
      } else {
        setError("Unable to add product. Please check the server.");
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="add-product-page">

      <div className="page-header">
        <div>
          <h1>Add Product</h1>
          <p>Create a new product for your shop inventory.</p>
        </div>

        <button className="back-button" onClick={onBack}>
          <ArrowLeft size={18} />
          Back to Products
        </button>
      </div>

      <div className="add-product-card">

        {success && (
          <div className="form-success">
            {success}
          </div>
        )}

        {error && (
          <div className="form-error">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>

          <div className="form-section">
            <h2>Basic Information</h2>

            <div className="form-grid">

              <div className="form-group full-width">
                <label>Product Name *</label>
                <input
                  type="text"
                  name="name"
                  value={formData.name}
                  onChange={handleChange}
                  placeholder="Example: Coca Cola 750ml"
                />
              </div>

              <div className="form-group">
                <label>SKU</label>
                <input
                  type="text"
                  name="sku"
                  value={formData.sku}
                  onChange={handleChange}
                  placeholder="Example: BEV005"
                />
              </div>

              <div className="form-group">
                <label>Barcode</label>
                <input
                  type="text"
                  name="barcode"
                  value={formData.barcode}
                  onChange={handleChange}
                  placeholder="Enter barcode"
                />
              </div>

              <div className="form-group">
                <label>Category *</label>
                <select
                  name="category"
                  value={formData.category}
                  onChange={handleChange}
                >
                  <option value="1">Beverages</option>
                </select>
              </div>

              <div className="form-group">
                <label>Unit *</label>
                <select
                  name="unit"
                  value={formData.unit}
                  onChange={handleChange}
                >
                  <option value="piece">Piece</option>
                  <option value="kg">Kg</option>
                  <option value="gram">Gram</option>
                  <option value="liter">Liter</option>
                  <option value="ml">ML</option>
                  <option value="box">Box</option>
                  <option value="packet">Packet</option>
                  <option value="dozen">Dozen</option>
                </select>
              </div>

            </div>
          </div>

          <div className="form-section">
            <h2>Pricing & Stock</h2>

            <div className="form-grid">

              <div className="form-group">
                <label>Purchase Price *</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  name="purchase_price"
                  value={formData.purchase_price}
                  onChange={handleChange}
                  placeholder="0.00"
                />
              </div>

              <div className="form-group">
                <label>Selling Price *</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  name="selling_price"
                  value={formData.selling_price}
                  onChange={handleChange}
                  placeholder="0.00"
                />
              </div>

              <div className="form-group">
                <label>GST Rate (%)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  max="100"
                  name="gst_rate"
                  value={formData.gst_rate}
                  onChange={handleChange}
                  placeholder="18"
                />
              </div>

              <div className="form-group">
                <label>Minimum Stock *</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  name="minimum_stock"
                  value={formData.minimum_stock}
                  onChange={handleChange}
                  placeholder="20"
                />
              </div>

            </div>
          </div>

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
              {saving ? "Saving..." : "Save Product"}
            </button>

          </div>

        </form>

      </div>
    </div>
  );
}

export default AddProduct;