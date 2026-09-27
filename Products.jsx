
import { useEffect, useState } from "react";
import axios from "axios";
import {
  Search,
  Package,
  AlertTriangle,
  CheckCircle,
  XCircle,
  RefreshCw,
} from "lucide-react";

const API_BASE = "http://127.0.0.1:8000/api";

function Products({ onAddProduct, refreshKey, stockFilter = "all"}) {
  const [products, setProducts] = useState([]);
  const [stock, setStock] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState(stockFilter);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchProducts = async () => {
    try {
      setLoading(true);
      setError("");

      const [productsResponse, stockResponse] = await Promise.all([
        axios.get(`${API_BASE}/products/?shop=1`),
        axios.get(`${API_BASE}/stock/?shop=1`),
      ]);

      setProducts(productsResponse.data);
      setStock(stockResponse.data);
    } catch (err) {
      console.error(err);
      setError("Unable to load products.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProducts();
  }, [refreshKey]);
  useEffect(() => {
  setStatusFilter(stockFilter);
}, [stockFilter]);

  const getStockInfo = (productId) => {
    return stock.find((item) => item.product === productId);
  };

  const filteredProducts = products.filter((product) => {
  const text = search.toLowerCase();

  const matchesSearch =
    product.name?.toLowerCase().includes(text) ||
    product.sku?.toLowerCase().includes(text) ||
    product.barcode?.toLowerCase().includes(text);

  const stockInfo = getStockInfo(product.id);

  const matchesStatus =
    statusFilter === "all" ||
    stockInfo?.stock_status === statusFilter;

  return matchesSearch && matchesStatus;
});

  const getStatusIcon = (status) => {
    if (status === "in_stock") {
      return <CheckCircle size={16} />;
    }

    if (status === "low_stock") {
      return <AlertTriangle size={16} />;
    }

    return <XCircle size={16} />;
  };

  const getStatusLabel = (status) => {
    if (status === "in_stock") return "In Stock";
    if (status === "low_stock") return "Low Stock";
    if (status === "out_of_stock") return "Out of Stock";

    return "Unknown";
  };

  if (loading) {
    return (
      <div className="page-loading">
        <RefreshCw className="spin" size={28} />
        <p>Loading products...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="page-error">
        <XCircle size={30} />
        <p>{error}</p>

        <button onClick={fetchProducts}>
          Try Again
        </button>
      </div>
    );
  }

  const inStockCount = stock.filter(
    (item) => item.stock_status === "in_stock"
  ).length;

  const lowStockCount = stock.filter(
    (item) => item.stock_status === "low_stock"
  ).length;

  const outOfStockCount = stock.filter(
    (item) => item.stock_status === "out_of_stock"
  ).length;

  return (
    <div className="products-page">

      {/* Page Header */}
      <div className="page-header">
        <div>
          <h1>Products</h1>
          <p>Manage your shop products and inventory.</p>
        </div>

        <div className="page-header-actions">
          <button
            className="add-product-button"
            onClick={onAddProduct}
          >
            + Add Product
          </button>

          <button
            className="refresh-button"
            onClick={fetchProducts}
          >
            <RefreshCw size={17} />
            Refresh
          </button>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="product-summary">

        <div className="product-summary-card">
          <div className="summary-icon">
            <Package size={22} />
          </div>

          <div>
            <span>Total Products</span>
            <strong>{products.length}</strong>
          </div>
        </div>

        <div className="product-summary-card">
          <div className="summary-icon">
            <CheckCircle size={22} />
          </div>

          <div>
            <span>In Stock</span>
            <strong>{inStockCount}</strong>
          </div>
        </div>

        <div className="product-summary-card">
          <div className="summary-icon">
            <AlertTriangle size={22} />
          </div>

          <div>
            <span>Low Stock</span>
            <strong>{lowStockCount}</strong>
          </div>
        </div>

        <div className="product-summary-card">
          <div className="summary-icon">
            <XCircle size={22} />
          </div>

          <div>
            <span>Out of Stock</span>
            <strong>{outOfStockCount}</strong>
          </div>
        </div>

      </div>

      {/* Search */}
      {/* Search & Stock Filters */}
<div className="products-toolbar">

  <div className="product-search">
    <Search size={19} />

    <input
      type="text"
      placeholder="Search product, SKU or barcode..."
      value={search}
      onChange={(e) => setSearch(e.target.value)}
    />
  </div>

  <div className="stock-filter-buttons">

    <button
      className={statusFilter === "all" ? "active" : ""}
      onClick={() => setStatusFilter("all")}
    >
      All
    </button>

    <button
      className={statusFilter === "low_stock" ? "active" : ""}
      onClick={() => setStatusFilter("low_stock")}
    >
      <AlertTriangle size={15} />
      Low Stock
    </button>

    <button
      className={statusFilter === "out_of_stock" ? "active" : ""}
      onClick={() => setStatusFilter("out_of_stock")}
    >
      <XCircle size={15} />
      Out of Stock
    </button>

  </div>

</div>
      {/* Products Table */}
      <div className="products-table-card">

        <div className="table-header">
          <div>
            <h2>Product List</h2>
            <span>{filteredProducts.length} products</span>
          </div>
        </div>

        <div className="table-wrapper">

          <table className="products-table">

            <thead>
              <tr>
                <th>Product</th>
                <th>SKU</th>
                <th>Barcode</th>
                <th>Purchase Price</th>
                <th>Selling Price</th>
                <th>GST</th>
                <th>Stock</th>
                <th>Minimum</th>
                <th>Status</th>
              </tr>
            </thead>

            <tbody>

              {filteredProducts.map((product) => {

                const stockInfo = getStockInfo(product.id);

                return (
                  <tr key={product.id}>

                    <td>
                      <div className="product-name-cell">

                        <div className="product-icon">
                          <Package size={18} />
                        </div>

                        <div>
                          <strong>{product.name}</strong>
                          <span>{product.unit}</span>
                        </div>

                      </div>
                    </td>

                    <td>
                      <span className="sku-badge">
                        {product.sku}
                      </span>
                    </td>

                    <td>
                      {product.barcode || "—"}
                    </td>

                    <td>
                      ₹{parseFloat(product.purchase_price).toFixed(2)}
                    </td>

                    <td>
                      <strong>
                        ₹{parseFloat(product.selling_price).toFixed(2)}
                      </strong>
                    </td>

                    <td>
                      {product.gst_rate}%
                    </td>

                    <td>
                      <strong>
                        {stockInfo
                          ? stockInfo.available_quantity
                          : "—"}
                      </strong>
                    </td>

                    <td>
                      {product.minimum_stock}
                    </td>

                    <td>

                      {stockInfo ? (
                        <span
                          className={`stock-status ${stockInfo.stock_status}`}
                        >
                          {getStatusIcon(stockInfo.stock_status)}
                          {getStatusLabel(stockInfo.stock_status)}
                        </span>
                      ) : (
                        <span className="stock-status unknown">
                          —
                        </span>
                      )}

                    </td>

                  </tr>
                );
              })}

            </tbody>

          </table>

          {filteredProducts.length === 0 && (
            <div className="empty-products">
              <Package size={35} />
              <p>No products found.</p>
            </div>
          )}

        </div>
      </div>

    </div>
  );
}

export default Products;

