import { useEffect, useState } from "react";
import axios from "axios";
import {
  LayoutDashboard,
  Package,
  Users,
  Truck,
  ShoppingCart,
  IndianRupee,
  AlertTriangle,
  Bot,
  Menu,
  X,
  RefreshCw,
  Receipt,
} from "lucide-react";
import "./App.css";
import Products from "./Products";
import AddProduct from "./AddProduct";
import AddCustomer from "./AddCustomer";
import Purchase from "./Purchase";
import Sales from "./Sales";
import Customers from "./Customers";
import SalesList from "./SalesList";
import PurchaseList from "./PurchaseList";

const API_BASE = "http://127.0.0.1:8000/api";

function App() {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [activePage, setActivePage] = useState("dashboard");
  const [productRefreshKey, setProductRefreshKey] = useState(0);
  const [stockFilter, setStockFilter] = useState("all");

  const loadDashboard = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await axios.get(
        `${API_BASE}/dashboard/?shop=1`
      );

      setDashboard(response.data.data);
    } catch (err) {
      console.error(err);
      setError("Unable to load dashboard data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  if (loading) {
    return (
      <div className="loading-screen">
        <div className="loading-box">
          <Bot size={42} />
          <h2>AI Shopkeeper</h2>
          <p>Loading your dashboard...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="error-screen">
        <AlertTriangle size={45} />
        <h2>{error}</h2>
        <button onClick={loadDashboard}>
          <RefreshCw size={18} />
          Try Again
        </button>
      </div>
    );
  }

  return (
    <div className="app">

      {/* Mobile Header */}
      <header className="mobile-header">
        <button
          className="menu-button"
          onClick={() => setSidebarOpen(true)}
        >
          <Menu size={24} />
        </button>

        <div className="mobile-brand">
          <Bot size={25} />
          <span>AI Shopkeeper</span>
        </div>
      </header>

      {/* Overlay */}
      {sidebarOpen && (
        <div
          className="sidebar-overlay"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>

        <div className="sidebar-header">
          <div className="brand-icon">
            <Bot size={27} />
          </div>

          <div>
            <h2>AI Shopkeeper</h2>
            <span>Smart Business</span>
          </div>

          <button
            className="close-sidebar"
            onClick={() => setSidebarOpen(false)}
          >
            <X size={22} />
          </button>
        </div>

        <nav className="navigation">

          <button
          className={`nav-item ${activePage === "dashboard" ? "active" : ""}`}
          onClick={() => setActivePage("dashboard")}
          >
        <LayoutDashboard size={20} />
         Dashboard
        </button>

         <button
          className={`nav-item ${
            ["sales-list", "sales"].includes(activePage) ? "active" : ""
          }`}
          onClick={() => {
            setActivePage("sales-list");
            setSidebarOpen(false);
          }}
        >
          <ShoppingCart size={20} />
          Sales
        </button>
        <button
            className={`nav-item ${activePage === "products" ? "active" : ""}`}
              onClick={() => setActivePage("products")}
        >
                <Package size={20} />
              Products
          </button>

          <button className="nav-item">
            <Truck size={20} />
            Suppliers
          </button>
          <button
          className={`nav-item ${
            activePage === "purchase" ? "active" : ""
            }`}
         onClick={() => {
            setActivePage("purchase-list");
            setSidebarOpen(false);
          }}
          >
         <ShoppingCart size={20} />
           Purchases
          </button>

          <button
          className={`nav-item ${
           activePage === "customers" ? "active" : ""
           }`}
          onClick={() => {
          setActivePage("customers");
          setSidebarOpen(false);
          }}
          >
          <Users size={20} />
          Customers
          </button>

          <button className="nav-item">
            <Receipt size={20} />
            Reports
          </button>

        </nav>

        <div className="sidebar-bottom">
          <div className="ai-box">
            <Bot size={24} />
            <div>
              <strong>AI Assistant</strong>
              <p>Sell products using natural language.</p>
            </div>
          </div>
        </div>

      </aside>

      {/* Main Content */}
      
  <main className="main-content">
  {activePage === "sales-list" ? (
  <SalesList
    onNewSale={() => setActivePage("sales")}
  />
) : activePage === "sales" ? (
  <Sales
    onBack={() => setActivePage("sales-list")}
    onSaleCreated={() => {
      setActivePage("sales-list");
      loadDashboard();
    }}
  />
  ) : activePage === "products" ? (
    <Products
      onAddProduct={() => setActivePage("add-product")}
      refreshKey={productRefreshKey}
      stockFilter={stockFilter}
    />
  ) : activePage === "add-product" ? (
    <AddProduct
      onBack={() => setActivePage("products")}
      onProductAdded={() => {
        setProductRefreshKey((key) => key + 1);
        setActivePage("products");
      }}
    />
    ) : activePage === "customers" ? (
    <Customers
    onAddCustomer={() => setActivePage("add-customer")}
    />
    ) : activePage === "add-customer" ? (
  <AddCustomer
    onBack={() => setActivePage("dashboard")}
    onCustomerAdded={() => {
      setActivePage("dashboard");
      loadDashboard();
    }}
  />

 ) : activePage === "purchase-list" ? (
  <PurchaseList
    onNewPurchase={() => setActivePage("purchase")}
  />
) : activePage === "purchase" ? (
  <Purchase
    onBack={() => setActivePage("purchase-list")}
    onPurchaseCreated={() => {
      setProductRefreshKey((key) => key + 1);
      loadDashboard();
      setActivePage("purchase-list");
    }}
  />
    
  ) : (
    <>
        {/* Top Header */}
        <div className="topbar">

          <div>
            <p className="welcome-text">Welcome back 👋</p>
            <h1>Dashboard</h1>
            <p className="date-text">
              Business overview for {dashboard.date}
            </p>
          </div>

          <button
            className="refresh-button"
            onClick={loadDashboard}
          >
            <RefreshCw size={18} />
            Refresh
          </button>

        </div>

        {/* Stats */}
        <section className="stats-grid">

          <StatCard
            title="Today's Revenue"
            value={`₹${dashboard.today_revenue}`}
            icon={<IndianRupee size={24} />}
            className="revenue"
          />

          <StatCard
            title="Today's Sales"
            value={dashboard.today_sales_count}
            icon={<ShoppingCart size={24} />}
            className="sales"
          />

          <StatCard
            title="Total Products"
            value={dashboard.total_products}
            icon={<Package size={24} />}
            className="products"
          />

          <StatCard
            title="Customers"
            value={dashboard.total_customers}
            icon={<Users size={24} />}
            className="customers"
          />

        </section>

        {/* Main Grid */}
        <section className="dashboard-grid">

          {/* Recent Sales */}
          <div className="card recent-sales-card">

            <div className="card-header">
              <div>
                <h2>Recent Sales</h2>
                <p>Your latest transactions</p>
              </div>

              <Receipt size={22} />
            </div>

            <div className="sales-table-wrapper">

              <table className="sales-table">

                <thead>
                  <tr>
                    <th>Invoice</th>
                    <th>Customer</th>
                    <th>Date</th>
                    <th>Amount</th>
                    <th>Status</th>
                  </tr>
                </thead>

                <tbody>

                  {dashboard.recent_sales.map((sale) => (
                    <tr key={sale.id}>

                      <td>
                        <strong>{sale.invoice_number}</strong>
                      </td>

                      <td>{sale.customer}</td>

                      <td>{sale.sale_date}</td>

                      <td className="amount">
                        ₹{sale.total_amount}
                      </td>

                      <td>
                        <span className="status-badge">
                          {sale.status}
                        </span>
                      </td>

                    </tr>
                  ))}

                </tbody>

              </table>

            </div>

          </div>

          {/* Alerts */}
          <div className="right-column">

            <div className="card stock-card">

              <div className="card-header">

                <div>
                  <h2>Stock Alerts</h2>
                  <p>Inventory requiring attention</p>
                </div>

                <AlertTriangle size={22} />

              </div>

              <div className="stock-alert">

                <div className="alert-icon">
                  <AlertTriangle size={22} />
                </div>

                <div>
                  <strong>
                    {dashboard.low_stock_products} product
                    {dashboard.low_stock_products !== 1 ? "s" : ""}
                  </strong>

                  <p>
                    currently at or below minimum stock
                  </p>
                </div>

              </div>

              <button
                className="view-stock-button"
                onClick={() => {
                  setStockFilter("low");
                  setActivePage("products");
                }}
              >
                View Stock
              </button>

            </div>

            {/* AI Assistant */}
            <div className="card ai-card">

              <div className="ai-card-icon">
                <Bot size={30} />
              </div>

              <h2>AI Sales Assistant</h2>

              <p>
                Create sales quickly using natural language.
              </p>

              <div className="ai-example">
                "Rahul Kumar ko 2 Coca Cola 750ml sell karo."
              </div>

              <button className="ai-button">
                <Bot size={18} />
                Open AI Assistant
              </button>

            </div>

          </div>

        </section>

        {/* Quick Actions */}
        <section className="quick-actions">

          <h2>Quick Actions</h2>

          <div className="quick-grid">

            <QuickAction
            icon={<ShoppingCart size={22} />}
            title="New Sale"
             text="Create a new sale"
             onClick={() => setActivePage("sales")}
            />

            <QuickAction
            icon={<Package size={22} />}
            title="Add Product"
            text="Add a new product"
            onClick={() => setActivePage("add-product")}
            />

            <QuickAction
            icon={<Users size={22} />}
            title="Add Customer"
            text="Create a customer"
            onClick={() => setActivePage("add-customer")}
            />
            <QuickAction
              icon={<Truck size={22} />}
              title="New Purchase"
              text="Record stock purchase"
              onClick={() => setActivePage("purchase")}
            />

          </div>

        </section>
        </>
        )}
      </main>

    </div>
  );
}


/* ---------- Components ---------- */

function StatCard({
  title,
  value,
  icon,
  className,
}) {
  return (
    <div className={`stat-card ${className}`}>

      <div className="stat-icon">
        {icon}
      </div>

      <div>
        <p>{title}</p>
        <h2>{value}</h2>
      </div>

    </div>
  );
}
function QuickAction({
  icon,
  title,
  text,
  onClick,
}) {
  return (
    <button
      className="quick-action"
      onClick={onClick}
    >
      <div className="quick-icon">
        {icon}
      </div>

      <div>
        <strong>{title}</strong>
        <span>{text}</span>
      </div>
    </button>
  );
}
export default App;