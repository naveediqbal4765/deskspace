const API_URL = "http://127.0.0.1:8000";
const LOW_STOCK = 10;


// ---------- Shared helpers ----------

function esc(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML.replaceAll('"', "&quot;");
}

function price(value) {
  return "Rs. " + Math.round(Number(value || 0)).toLocaleString("en-PK");
}

function statusLabel(status) {
  const text = String(status || "").replaceAll("_", " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function getToken() {
  return localStorage.getItem("deskspace_token") || "";
}

function authHeaders(extra = {}) {
  const token = getToken();
  const headers = { ...extra };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
}

async function readApiError(response) {
  let message = `The API answered ${response.status}`;
  try {
    const errorData = await response.json();
    message = Array.isArray(errorData.detail)
      ? errorData.detail.map((item) => item.msg).join(", ")
      : (errorData.detail || message);
  } catch (_) {}
  return message;
}

function notify(message) {
  if (window.DeskSpaceUI && window.DeskSpaceUI.showToast) {
    window.DeskSpaceUI.showToast(message);
  }
}

// Works whether the API returns `name` or `first_name` + `last_name`
function displayName(user) {
  if (!user) return "";
  return (
    user.name ||
    [user.first_name, user.last_name].filter(Boolean).join(" ") ||
    user.full_name ||
    user.email ||
    ""
  );
}

function showConfirmModal(title, message) {
  return new Promise((resolve) => {
    const overlay = document.createElement("div");
    overlay.className = "modal-overlay is-open";
    overlay.innerHTML = `
      <div class="modal" style="max-width:440px;">
        <div class="modal__header">
          <h3 class="modal__title">${esc(title)}</h3>
        </div>
        <p style="font-size:15px; line-height:1.6; color:var(--color-muted); margin-bottom:24px;">${esc(message)}</p>
        <div style="display:flex; justify-content:flex-end; gap:12px;">
          <button type="button" class="btn btn--secondary btn--sm" data-confirm-cancel>Cancel</button>
          <button type="button" class="btn btn--danger btn--sm" data-confirm-ok>Confirm</button>
        </div>
      </div>
    `;
    document.body.appendChild(overlay);
    document.body.style.overflow = "hidden";

    const close = (result) => {
      overlay.remove();
      document.body.style.overflow = "";
      resolve(result);
    };

    overlay.querySelector("[data-confirm-cancel]").addEventListener("click", () => close(false));
    overlay.querySelector("[data-confirm-ok]").addEventListener("click", () => close(true));
    overlay.addEventListener("click", (e) => {
      if (e.target === overlay) close(false);
    });
  });
}

function productImage(path) {
  const prefix = window.location.pathname.includes("/pages/") ? "../" : "";
  if (!path) {
    return `${prefix}assets/images/hero-brass.jpg`;
  }
  if (path.startsWith("http")) return path;
  const clean = path.replace(/^\/+/, "");
  return `${prefix}${clean}`;
}


// ---------- Auth (login.html & register) ----------

function initAuthPage() {
  const loginForm = document.querySelector("#login-form");
  const registerForm = document.querySelector("#register-form");

  if (loginForm) {
    loginForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const email = document.querySelector("#login-email").value.trim();
      const password = document.querySelector("#login-password").value;

      try {
        const response = await fetch(`${API_URL}/auth/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email, password })
        });

        if (!response.ok) {
          throw new Error(await readApiError(response));
        }

        const data = await response.json();
        const token = data.access_token;
        localStorage.setItem("deskspace_token", token);

        const meResponse = await fetch(`${API_URL}/auth/me`, {
          headers: authHeaders()
        });
        const user = meResponse.ok ? await meResponse.json() : { role: "customer" };
        localStorage.setItem("deskspace_role", user.role || "customer");

        notify("Signed in successfully.");
        window.location.href = user.role === "admin" ? "admin.html" : "account.html";
      } catch (error) {
        console.error("Sign in failed:", error);
        notify(`Sign in failed: ${error.message}`);
      }
    });
  }

  if (registerForm) {
    registerForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const name = document.querySelector("#reg-name").value.trim();
      const email = document.querySelector("#reg-email").value.trim();
      const password = document.querySelector("#reg-password").value;

      try {
        const response = await fetch(`${API_URL}/auth/register`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name, email, password })
        });

        if (!response.ok) {
          throw new Error(await readApiError(response));
        }

        const loginResponse = await fetch(`${API_URL}/auth/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email, password })
        });

        if (loginResponse.ok) {
          const data = await loginResponse.json();
          localStorage.setItem("deskspace_token", data.access_token);
          localStorage.setItem("deskspace_role", "customer");
        }

        notify("Account created successfully.");
        window.location.href = "account.html";
      } catch (error) {
        console.error("Registration failed:", error);
        notify(`Registration failed: ${error.message}`);
      }
    });
  }
}


// ---------- Shop page (shop.html) ----------

let shopProducts = [];
let shopCategories = [];

async function initShopPage() {
  const grid = document.querySelector("#shop-products-grid");
  const pillsContainer = document.querySelector("#shop-category-pills");
  const countEl = document.querySelector("#shop-count");
  const searchInput = document.querySelector("#shop-search-input");
  const categorySelect = document.querySelector("#shop-category-select");
  if (!grid) return;

  try {
    const [catRes, prodRes] = await Promise.all([
      fetch(`${API_URL}/categories`),
      fetch(`${API_URL}/products`)
    ]);

    if (catRes.ok) shopCategories = await catRes.json();
    if (prodRes.ok) shopProducts = await prodRes.json();
  } catch (error) {
    console.warn("Backend unavailable, using preview data:", error.message);
    return;
  }

  if (!shopProducts.length && !shopCategories.length) return;

  const params = new URLSearchParams(window.location.search);
  let activeCategory = params.get("category") || "all";
  let query = "";
  let sortBy = "featured";

  if (pillsContainer && shopCategories.length) {
    pillsContainer.innerHTML =
      `<button class="pill ${activeCategory === "all" ? "is-active" : ""}" data-category="all">All</button>` +
      shopCategories.map((cat) => `
        <button class="pill ${activeCategory === cat.slug ? "is-active" : ""}" data-category="${esc(cat.slug)}">
          ${esc(cat.name)}
        </button>
      `).join("");

    pillsContainer.addEventListener("click", (event) => {
      const btn = event.target.closest("[data-category]");
      if (!btn) return;
      activeCategory = btn.dataset.category;
      pillsContainer.querySelectorAll(".pill").forEach((p) => p.classList.toggle("is-active", p === btn));
      renderShop();
    });
  }

  if (categorySelect && shopCategories.length) {
    categorySelect.innerHTML =
      `<option value="all">Category: All</option>` +
      shopCategories.map((cat) => `<option value="${esc(cat.slug)}">${esc(cat.name)}</option>`).join("");
    categorySelect.value = activeCategory;
    categorySelect.addEventListener("change", () => {
      activeCategory = categorySelect.value;
      if (pillsContainer) {
        pillsContainer.querySelectorAll(".pill").forEach((p) => p.classList.toggle("is-active", p.dataset.category === activeCategory));
      }
      renderShop();
    });
  }

  if (searchInput) {
    searchInput.addEventListener("input", (event) => {
      query = event.target.value.trim().toLowerCase();
      renderShop();
    });
  }

  function renderShop() {
    const activeCatObj = shopCategories.find((c) => c.slug === activeCategory);
    let list = shopProducts.filter((p) => {
      const matchCat = activeCategory === "all" || (activeCatObj && p.category_id === activeCatObj.id);
      const matchQuery = !query || p.name.toLowerCase().includes(query);
      return matchCat && matchQuery;
    });

    if (sortBy === "price-asc") list.sort((a, b) => Number(a.price) - Number(b.price));
    if (sortBy === "price-desc") list.sort((a, b) => Number(b.price) - Number(a.price));
    if (sortBy === "name-asc") list.sort((a, b) => a.name.localeCompare(b.name));

    if (countEl) {
      countEl.textContent = `Showing ${list.length} object${list.length === 1 ? "" : "s"}`;
    }

    if (!list.length) {
      grid.innerHTML = `<div style="grid-column:1/-1;text-align:center;padding:80px 0;color:var(--color-muted);">No objects match your filter.</div>`;
      return;
    }

    grid.innerHTML = list.map((product) => {
      const cat = shopCategories.find((c) => c.id === product.category_id);
      return `
        <a href="product.html?slug=${esc(product.slug)}" class="product-card" data-id="${esc(product.id)}">
          <div class="product-card__image">
            <img src="${esc(productImage(product.image_path))}" alt="${esc(product.name)}" loading="lazy">
          </div>
          <div class="product-card__info">
            <span class="product-card__name">${esc(product.name)}</span>
            <span class="product-card__category">${esc(cat ? cat.name : "")}</span>
            <span class="product-card__price">${price(product.price)}</span>
            <button type="button" class="product-card__add-btn" data-api-add="${esc(product.id)}">Add to Cart</button>
          </div>
        </a>
      `;
    }).join("");

    if (window.DeskSpaceUI) {
      window.DeskSpaceUI.revealGroup(".product-card", 24, 70);
      window.DeskSpaceUI.initImageFade();
    }
  }

  renderShop();
}


// ---------- Product detail page (product.html) ----------

async function initProductDetailPage() {
  const titleEl = document.querySelector("#pd-title");
  if (!titleEl) return;

  const params = new URLSearchParams(window.location.search);
  const slug = params.get("slug");
  if (!slug) return;

  try {
    const response = await fetch(`${API_URL}/products/${encodeURIComponent(slug)}`);
    if (!response.ok) return;

    const product = await response.json();
    document.title = `${product.name} — DESKSPACE®`;
    document.querySelector("#pd-breadcrumb-name").textContent = product.name;
    titleEl.textContent = product.name;
    document.querySelector("#pd-price").textContent = price(product.price);
    document.querySelector("#pd-desc").textContent = product.description || "";
    const mainImg = document.querySelector("#pd-main-img");
    if (mainImg) {
      mainImg.src = productImage(product.image_path);
      mainImg.alt = product.name;
    }

    const addBtn = document.querySelector("#pd-add-btn");
    if (addBtn) {
      addBtn.onclick = async () => {
        const qty = Number(document.querySelector("#pd-qty-val")?.textContent || 1);
        await addCartItem(product.id, qty);
      };
    }
  } catch (error) {
    console.warn("Could not load product from API:", error.message);
  }
}


// ---------- Cart helpers (Redis-backed when signed in) ----------

async function syncCartFromApi() {
  if (!getToken() || !window.DeskSpaceUI) return;

  try {
    const response = await fetch(`${API_URL}/customer/cart`, {
      headers: authHeaders()
    });
    if (!response.ok) return;

    const cart = await response.json();
    const mapped = (cart.items || []).map((item) => ({
      id: item.product_id,
      name: item.product_name,
      price: Number(item.unit_price),
      quantity: item.quantity,
      image: "https://images.unsplash.com/photo-1583485088034-697b5bc54ccd?w=300&h=300&fit=crop&q=80"
    }));

    window.DeskSpaceUI.cartState.items = mapped;
    localStorage.setItem("deskspace_cart", JSON.stringify(mapped));
    window.DeskSpaceUI.updateCartUI();
  } catch (error) {
    console.warn("Could not sync cart from API:", error.message);
  }
}

async function addCartItem(productId, quantity = 1) {
  if (!getToken()) {
    notify("Please sign in to sync your cart.");
    return;
  }

  try {
    const response = await fetch(`${API_URL}/customer/cart/items`, {
      method: "POST",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ product_id: productId, quantity })
    });

    if (!response.ok) {
      throw new Error(await readApiError(response));
    }

    notify("Added to cart.");
  } catch (error) {
    notify(`Cart error: ${error.message}`);
  }
}

document.addEventListener("click", (event) => {
  const btn = event.target.closest("[data-api-add]");
  if (!btn) return;
  event.preventDefault();
  event.stopPropagation();
  addCartItem(btn.dataset.apiAdd, 1);
});


// ---------- Checkout page (checkout.html) ----------

function initCheckoutPage() {
  const form = document.querySelector("#checkout-form");
  if (!form) return;

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!getToken()) {
      notify("Please sign in before placing an order.");
      window.location.href = "login.html";
      return;
    }

    const data = new FormData(form);
    const payload = {
      delivery_full_name: (data.get("delivery_full_name") || "").trim(),
      delivery_phone: (data.get("delivery_phone") || "").trim(),
      delivery_address_line: (data.get("delivery_address_line") || "").trim(),
      delivery_city: (data.get("delivery_city") || "").trim(),
      delivery_postal_code: (data.get("delivery_postal_code") || "").trim() || null
    };

    try {
      const response = await fetch(`${API_URL}/customer/orders/checkout`, {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify(payload)
      });

      if (!response.ok) {
        throw new Error(await readApiError(response));
      }

      const order = await response.json();
      const orderNum = document.querySelector("#co-order-number");
      if (orderNum) orderNum.textContent = order.order_number;

      form.style.display = "none";
      const confirmation = document.querySelector("#co-confirmation");
      if (confirmation) confirmation.style.display = "block";
      localStorage.removeItem("deskspace_cart");
    } catch (error) {
      console.error("Checkout failed:", error);
      notify(`Checkout failed: ${error.message}`);
    }
  });
}


// ---------- Account page (account.html) ----------

let customerOrders = [];

async function loadAccountProfile(nameEl) {
  try {
    const meRes = await fetch(`${API_URL}/auth/me`, { headers: authHeaders() });

    if (meRes.status === 401) {
      localStorage.removeItem("deskspace_token");
      localStorage.removeItem("deskspace_role");
      window.location.href = "login.html";
      return;
    }

    if (!meRes.ok) {
      throw new Error(`${meRes.status}: ${await readApiError(meRes)}`);
    }

    const user = await meRes.json();
    const fullName = displayName(user);

    nameEl.textContent = fullName || "Your account";

    const setValue = (selector, value) => {
      const el = document.querySelector(selector);
      if (el) el.value = value || "";
    };
    setValue("#acc-input-name", fullName);
    setValue("#acc-input-email", user.email);
    setValue("#acc-input-role", user.role || "customer");
  } catch (error) {
    console.error("Profile load failed:", error);
    nameEl.textContent = "Could not load profile";
    notify(`Profile error: ${error.message}`);
  }
}

async function loadAccountOrders() {
  const tbody = document.querySelector("#acc-orders-tbody");
  try {
    const ordersRes = await fetch(`${API_URL}/customer/orders`, { headers: authHeaders() });

    if (!ordersRes.ok) {
      throw new Error(`${ordersRes.status}: ${await readApiError(ordersRes)}`);
    }

    customerOrders = await ordersRes.json();
    if (!Array.isArray(customerOrders)) customerOrders = [];

    if (!tbody) return;

    tbody.innerHTML = customerOrders.length
      ? customerOrders.map((order) => {
          const itemCount = (order.items || []).length;
          return `
            <tr>
              <td><strong>${esc(order.order_number)}</strong></td>
              <td>${new Date(order.created_at).toLocaleDateString()}</td>
              <td>${itemCount} item${itemCount === 1 ? "" : "s"}</td>
              <td><span class="status-badge status-badge--${esc(order.status)}">${esc(statusLabel(order.status))}</span></td>
              <td><strong>${price(order.total)}</strong></td>
              <td style="display:flex; gap:8px;">
                <button type="button" class="btn btn--ghost btn--sm" data-customer-order-detail="${esc(order.id)}">Details</button>
                ${order.status === "pending" ? `<button type="button" class="btn btn--danger btn--sm" data-customer-order-cancel="${esc(order.id)}">Cancel</button>` : ""}
              </td>
            </tr>
          `;
        }).join("")
      : `<tr><td colspan="6" style="text-align:center;color:var(--color-muted);">You haven't placed any orders yet.</td></tr>`;
  } catch (error) {
    console.error("Orders load failed:", error);
    if (tbody) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:var(--color-muted);">Could not load orders.</td></tr>`;
    }
  }
}

async function initAccountPage() {
  const nameEl = document.querySelector("#acc-name");
  if (!nameEl || !getToken()) return;

  // Profile and orders load independently so one failure can't hide the other.
  await Promise.all([loadAccountProfile(nameEl), loadAccountOrders()]);

  // Bind the delete button only once (initAccountPage re-runs after cancelling an order).
  const deleteBtn = document.querySelector("#acc-delete-btn");
  if (deleteBtn && !deleteBtn.dataset.bound) {
    deleteBtn.dataset.bound = "1";
    deleteBtn.addEventListener("click", async () => {
      const ok = await showConfirmModal(
        "Delete Account",
        "Are you sure you want to delete your account? This will deactivate your profile."
      );
      if (!ok) return;
      try {
        const res = await fetch(`${API_URL}/auth/me`, {
          method: "DELETE",
          headers: authHeaders()
        });
        if (!res.ok) throw new Error(await readApiError(res));
        if (window.DeskSpaceUI) window.DeskSpaceUI.clearAuthSession();
        notify("Account deleted.");
        setTimeout(() => { window.location.href = "login.html"; }, 600);
      } catch (error) {
        console.error("Delete account failed:", error);
        notify(`Could not delete account: ${error.message}`);
      }
    });
  }
}

document.addEventListener("click", (event) => {
  const btn = event.target.closest("[data-customer-order-detail]");
  if (!btn) return;
  const order = customerOrders.find((o) => String(o.id) === btn.dataset.customerOrderDetail);
  if (!order) return;

  const modal = document.querySelector("#order-detail-modal");
  if (!modal) return;
  modal.querySelector(".modal__title").textContent = `Order ${order.order_number}`;
  const body = modal.querySelector(".modal__title").closest(".modal").querySelector("div[style*='flex-direction:column']");
  if (body) {
    body.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <span style="color:var(--color-muted); font-size:14px;">Placed ${new Date(order.created_at).toLocaleDateString()}</span>
        <span class="status-badge status-badge--${esc(order.status)}">${esc(statusLabel(order.status))}</span>
      </div>
      <div style="border-top:1px solid var(--color-border); border-bottom:1px solid var(--color-border); padding:16px 0; display:flex; flex-direction:column; gap:10px;">
        ${(order.items || []).map((item) => `
          <div style="display:flex; justify-content:space-between; font-size:14px;">
            <span>${esc(item.product_name)} × ${item.quantity}</span>
            <span>${price(item.total_price)}</span>
          </div>
        `).join("")}
      </div>
      <div style="display:flex; justify-content:space-between; font-size:14px; color:var(--color-muted);">
        <span>Payment: ${esc(String(order.payment_method || "").toUpperCase())}</span>
        <span>Payment Status: <strong style="color:var(--color-dark);">${esc(statusLabel(order.payment_status))}</strong></span>
      </div>
      <div style="display:flex; justify-content:space-between; font-weight:600; font-size:16px;">
        <span>Total</span>
        <span>${price(order.total)}</span>
      </div>
      <div style="background:var(--color-cream); padding:16px; border-radius:var(--radius-md); font-size:14px;">
        <strong style="display:block; margin-bottom:4px;">Delivery Address</strong>
        <span style="color:var(--color-muted);">${esc(order.full_name)} · ${esc(order.phone)}<br>${esc(order.address_line)}, ${esc(order.city)} ${esc(order.postal_code || "")}</span>
      </div>
    `;
  }
  modal.classList.add("is-open");
  document.body.style.overflow = "hidden";
});

document.addEventListener("click", async (event) => {
  const cancelBtn = event.target.closest("[data-customer-order-cancel]");
  if (!cancelBtn) return;
  const ok = await showConfirmModal("Cancel Order", "Are you sure you want to cancel this pending order?");
  if (!ok) return;

  try {
    const res = await fetch(`${API_URL}/customer/orders/${cancelBtn.dataset.customerOrderCancel}`, {
      method: "DELETE",
      headers: authHeaders()
    });
    if (!res.ok) throw new Error(await readApiError(res));
    notify("Order cancelled.");
    await initAccountPage();
  } catch (error) {
    console.error("Cancel order failed:", error);
    notify(`Could not cancel order: ${error.message}`);
  }
});


// ---------- Admin page (admin.html) ----------

let adminCategories = [];
let adminProducts = [];
let adminOrders = [];
let editingProductId = null;
let editingCategoryId = null;
let adminEventsBound = false;

function closeAdminModals() {
  document.querySelectorAll(".modal-overlay.is-open").forEach((m) => m.classList.remove("is-open"));
  document.body.style.overflow = "";
}

async function initAdminPage() {
  const prodTbody = document.querySelector("#admin-products-tbody");
  if (!prodTbody || !getToken()) return;

  try {
    const [catsRes, prodsRes, ordersRes, custsRes] = await Promise.all([
      fetch(`${API_URL}/admin/categories`, { headers: authHeaders() }),
      fetch(`${API_URL}/admin/products`, { headers: authHeaders() }),
      fetch(`${API_URL}/admin/orders`, { headers: authHeaders() }),
      fetch(`${API_URL}/admin/customers`, { headers: authHeaders() })
    ]);

    if (catsRes.status === 401 || prodsRes.status === 401 || ordersRes.status === 401) {
      localStorage.removeItem("deskspace_token");
      localStorage.removeItem("deskspace_role");
      window.location.href = "login.html";
      return;
    }

    adminCategories = catsRes.ok ? await catsRes.json() : [];
    adminProducts = prodsRes.ok ? await prodsRes.json() : [];
    adminOrders = ordersRes.ok ? await ordersRes.json() : [];
    const adminCustomers = custsRes.ok ? await custsRes.json() : [];

    // Stats
    const revenue = adminOrders.reduce((sum, o) => sum + Number(o.total || 0), 0);
    const activeProds = adminProducts.filter((p) => p.is_active).length;
    const lowStock = adminProducts.filter((p) => p.is_active && p.stock_quantity < LOW_STOCK).length;

    const revEl = document.querySelector("#stat-revenue");
    const ordEl = document.querySelector("#stat-orders");
    const prodEl = document.querySelector("#stat-products");
    const lowEl = document.querySelector("#stat-low-stock");
    if (revEl) revEl.textContent = price(revenue);
    if (ordEl) ordEl.textContent = String(adminOrders.length);
    if (prodEl) prodEl.textContent = String(activeProds);
    if (lowEl) lowEl.textContent = String(lowStock);

    // Recent orders
    const recentTbody = document.querySelector("#admin-recent-orders-tbody");
    if (recentTbody) {
      recentTbody.innerHTML = adminOrders.length
        ? adminOrders.slice(0, 5).map((o) => `
          <tr>
            <td><strong>${esc(o.order_number)}</strong></td>
            <td>${esc(o.full_name)}</td>
            <td>${new Date(o.created_at).toLocaleDateString()}</td>
            <td><span class="status-badge status-badge--${esc(o.status)}">${esc(statusLabel(o.status))}</span></td>
            <td><strong>${price(o.total)}</strong></td>
          </tr>
        `).join("")
        : `<tr><td colspan="5" style="text-align:center;color:var(--color-muted);">No orders yet.</td></tr>`;
    }

    // Product modal category dropdown
    const prodCatSelect = document.querySelector("#admin-product-category");
    if (prodCatSelect) {
      prodCatSelect.innerHTML = adminCategories.map((c) =>
        `<option value="${esc(c.id)}">${esc(c.name)}</option>`
      ).join("");
    }

    // Products table
    prodTbody.innerHTML = adminProducts.length
      ? adminProducts.map((p) => {
        const cat = adminCategories.find((c) => c.id === p.category_id);
        return `
          <tr>
            <td><strong>${esc(p.name)}</strong></td>
            <td><code>${esc(p.sku)}</code></td>
            <td>${esc(cat ? cat.name : "—")}</td>
            <td>${price(p.price)}</td>
            <td>${p.stock_quantity}</td>
            <td><span class="status-badge status-badge--${p.is_active ? "active" : "inactive"}">${p.is_active ? "Active" : "Inactive"}</span></td>
            <td style="display:flex; gap:8px;">
              <button type="button" class="btn btn--ghost btn--sm" data-admin-edit-prod="${esc(p.id)}">Edit</button>
              <button type="button" class="btn btn--danger btn--sm" data-admin-toggle-prod="${esc(p.id)}" data-active="${p.is_active}">
                ${p.is_active ? "Deactivate" : "Activate"}
              </button>
            </td>
          </tr>
        `;
      }).join("")
      : `<tr><td colspan="7" style="text-align:center;color:var(--color-muted);">No products found.</td></tr>`;

    // Categories table
    const catTbody = document.querySelector("#admin-categories-tbody");
    if (catTbody) {
      catTbody.innerHTML = adminCategories.length
        ? adminCategories.map((c) => `
          <tr>
            <td><strong>${esc(c.name)}</strong></td>
            <td><code>${esc(c.slug)}</code></td>
            <td><span class="status-badge status-badge--${c.is_active ? "active" : "inactive"}">${c.is_active ? "Active" : "Inactive"}</span></td>
            <td style="display:flex; gap:8px;">
              <button type="button" class="btn btn--ghost btn--sm" data-admin-edit-cat="${esc(c.id)}">Edit</button>
              <button type="button" class="btn btn--danger btn--sm" data-admin-toggle-cat="${esc(c.id)}" data-active="${c.is_active}">
                ${c.is_active ? "Deactivate" : "Activate"}
              </button>
            </td>
          </tr>
        `).join("")
        : `<tr><td colspan="4" style="text-align:center;color:var(--color-muted);">No categories found.</td></tr>`;
    }

    // Orders table
    renderAdminOrders(adminOrders);

    // Customers table
    const custTbody = document.querySelector("#admin-customers-tbody");
    if (custTbody) {
      custTbody.innerHTML = adminCustomers.length
        ? adminCustomers.map((u) => `
          <tr>
            <td><strong>${esc(displayName(u))}</strong></td>
            <td>${esc(u.email)}</td>
            <td>${new Date(u.created_at).toLocaleDateString()}</td>
            <td><span class="status-badge status-badge--${u.is_active ? "active" : "inactive"}">${u.is_active ? "Active" : "Inactive"}</span></td>
            <td>
              <button type="button" class="btn btn--danger btn--sm" data-admin-toggle-cust="${esc(u.id)}" data-active="${u.is_active}">
                ${u.is_active ? "Deactivate" : "Activate"}
              </button>
            </td>
          </tr>
        `).join("")
        : `<tr><td colspan="5" style="text-align:center;color:var(--color-muted);">No customers found.</td></tr>`;
    }

    if (!adminEventsBound) {
      bindAdminEvents();
      adminEventsBound = true;
    }
  } catch (error) {
    console.error("Could not load admin data:", error);
  }
}

function renderAdminOrders(orders) {
  const ordersTbody = document.querySelector("#admin-orders-tbody");
  if (!ordersTbody) return;
  ordersTbody.innerHTML = orders.length
    ? orders.map((o) => `
      <tr>
        <td><strong>${esc(o.order_number)}</strong></td>
        <td>${esc(o.full_name)}</td>
        <td>${esc(String(o.payment_method).toUpperCase())} · ${esc(statusLabel(o.payment_status))}</td>
        <td>${price(o.total)}</td>
        <td><span class="status-badge status-badge--${esc(o.status)}">${esc(statusLabel(o.status))}</span></td>
        <td>
          <select class="shop-sort" style="padding:6px 32px 6px 12px; font-size:11px;" data-admin-order-status="${esc(o.id)}">
            ${["pending", "confirmed", "processing", "shipped", "delivered", "cancelled"].map((s) =>
              `<option value="${s}" ${o.status === s ? "selected" : ""}>${statusLabel(s)}</option>`
            ).join("")}
          </select>
        </td>
      </tr>
    `).join("")
    : `<tr><td colspan="6" style="text-align:center;color:var(--color-muted);">No orders found.</td></tr>`;
}

function bindAdminEvents() {
  const prodForm = document.querySelector("#admin-product-form");
  const catForm = document.querySelector("#admin-category-form");
  const ordersFilter = document.querySelector("#admin-orders-filter");

  // Reset editing IDs when clicking "+ Add Product" or "+ Add Category"
  document.querySelector('[data-modal-open="#product-modal"]')?.addEventListener("click", () => {
    editingProductId = null;
    if (prodForm) prodForm.reset();
  });
  document.querySelector('[data-modal-open="#category-modal"]')?.addEventListener("click", () => {
    editingCategoryId = null;
    if (catForm) catForm.reset();
  });

  // Orders status filter
  if (ordersFilter) {
    ordersFilter.addEventListener("change", () => {
      const val = ordersFilter.value;
      const filtered = val === "all" ? adminOrders : adminOrders.filter((o) => o.status === val);
      renderAdminOrders(filtered);
    });
  }

  // Product create / update
  if (prodForm) {
    prodForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const data = new FormData(prodForm);
      const payload = {
        name: (data.get("name") || "").trim(),
        sku: (data.get("sku") || "").trim(),
        category_id: data.get("category_id"),
        price: Number(data.get("price")),
        stock_quantity: Number(data.get("stock_quantity")),
        image_path: (data.get("image_path") || "").trim() || null,
        description: (data.get("description") || "").trim() || null
      };

      const isEdit = Boolean(editingProductId);
      const url = isEdit ? `${API_URL}/admin/products/${editingProductId}` : `${API_URL}/admin/products`;
      try {
        const response = await fetch(url, {
          method: isEdit ? "PATCH" : "POST",
          headers: authHeaders({ "Content-Type": "application/json" }),
          body: JSON.stringify(payload)
        });
        if (!response.ok) throw new Error(await readApiError(response));
        closeAdminModals();
        notify(isEdit ? "Product updated." : "Product created.");
        await initAdminPage();
      } catch (error) {
        console.error("Could not save product:", error);
        notify(`Could not save product: ${error.message}`);
      }
    });
  }

  // Category create / update
  if (catForm) {
    catForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const data = new FormData(catForm);
      const payload = {
        name: (data.get("name") || "").trim(),
        description: (data.get("description") || "").trim() || null,
        image_path: (data.get("image_path") || "").trim() || null
      };

      const isEdit = Boolean(editingCategoryId);
      const url = isEdit ? `${API_URL}/admin/categories/${editingCategoryId}` : `${API_URL}/admin/categories`;
      try {
        const response = await fetch(url, {
          method: isEdit ? "PATCH" : "POST",
          headers: authHeaders({ "Content-Type": "application/json" }),
          body: JSON.stringify(payload)
        });
        if (!response.ok) throw new Error(await readApiError(response));
        closeAdminModals();
        notify(isEdit ? "Category updated." : "Category created.");
        await initAdminPage();
      } catch (error) {
        console.error("Could not save category:", error);
        notify(`Could not save category: ${error.message}`);
      }
    });
  }

  // Table action buttons (Edit, Activate/Deactivate)
  document.addEventListener("click", async (event) => {
    const editProd = event.target.closest("[data-admin-edit-prod]");
    if (editProd && prodForm) {
      const p = adminProducts.find((item) => item.id === editProd.dataset.adminEditProd);
      if (!p) return;
      editingProductId = p.id;
      prodForm.elements.name.value = p.name || "";
      prodForm.elements.sku.value = p.sku || "";
      prodForm.elements.category_id.value = p.category_id || "";
      prodForm.elements.price.value = p.price || "";
      prodForm.elements.stock_quantity.value = p.stock_quantity ?? 0;
      prodForm.elements.image_path.value = p.image_path || "";
      prodForm.elements.description.value = p.description || "";
      document.querySelector("#product-modal")?.classList.add("is-open");
      document.body.style.overflow = "hidden";
      return;
    }

    const toggleProd = event.target.closest("[data-admin-toggle-prod]");
    if (toggleProd) {
      const id = toggleProd.dataset.adminToggleProd;
      const isActive = toggleProd.dataset.active === "true";
      const url = isActive ? `${API_URL}/admin/products/${id}` : `${API_URL}/admin/products/${id}/activate`;
      try {
        const response = await fetch(url, {
          method: isActive ? "DELETE" : "PATCH",
          headers: authHeaders()
        });
        if (!response.ok) throw new Error(await readApiError(response));
        notify(isActive ? "Product deactivated." : "Product activated.");
        await initAdminPage();
      } catch (error) {
        console.error("Product action failed:", error);
        notify(`Action failed: ${error.message}`);
      }
      return;
    }

    const editCat = event.target.closest("[data-admin-edit-cat]");
    if (editCat && catForm) {
      const c = adminCategories.find((item) => item.id === editCat.dataset.adminEditCat);
      if (!c) return;
      editingCategoryId = c.id;
      catForm.elements.name.value = c.name || "";
      catForm.elements.description.value = c.description || "";
      catForm.elements.image_path.value = c.image_path || "";
      document.querySelector("#category-modal")?.classList.add("is-open");
      document.body.style.overflow = "hidden";
      return;
    }

    const toggleCat = event.target.closest("[data-admin-toggle-cat]");
    if (toggleCat) {
      const id = toggleCat.dataset.adminToggleCat;
      const isActive = toggleCat.dataset.active === "true";
      const url = isActive ? `${API_URL}/admin/categories/${id}` : `${API_URL}/admin/categories/${id}/activate`;
      try {
        const response = await fetch(url, {
          method: isActive ? "DELETE" : "PATCH",
          headers: authHeaders()
        });
        if (!response.ok) throw new Error(await readApiError(response));
        notify(isActive ? "Category deactivated." : "Category activated.");
        await initAdminPage();
      } catch (error) {
        console.error("Category action failed:", error);
        notify(`Action failed: ${error.message}`);
      }
      return;
    }

    const toggleCust = event.target.closest("[data-admin-toggle-cust]");
    if (toggleCust) {
      const id = toggleCust.dataset.adminToggleCust;
      const isActive = toggleCust.dataset.active === "true";
      const url = isActive ? `${API_URL}/admin/customers/${id}` : `${API_URL}/admin/customers/${id}/activate`;
      try {
        const response = await fetch(url, {
          method: isActive ? "DELETE" : "PATCH",
          headers: authHeaders()
        });
        if (!response.ok) throw new Error(await readApiError(response));
        notify(isActive ? "Customer deactivated." : "Customer activated.");
        await initAdminPage();
      } catch (error) {
        console.error("Customer action failed:", error);
        notify(`Action failed: ${error.message}`);
      }
    }
  });
}

document.addEventListener("change", async (event) => {
  const sel = event.target.closest("[data-admin-order-status]");
  if (!sel) return;
  const orderId = sel.dataset.adminOrderStatus;
  try {
    const response = await fetch(`${API_URL}/admin/orders/${orderId}/status`, {
      method: "PATCH",
      headers: authHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({ status: sel.value })
    });
    if (!response.ok) throw new Error(await readApiError(response));
    notify(`Order status updated to ${sel.value}.`);
  } catch (error) {
    console.error("Order status update failed:", error);
    notify(`Update failed: ${error.message}`);
  }
});


// ---------- Collections page (collections.html) ----------

async function initCollectionsPage() {
  const container = document.querySelector("#collections-list");
  if (!container) return;

  try {
    const response = await fetch(`${API_URL}/categories`);
    if (!response.ok) return;
    const cats = await response.json();
    if (!cats.length) return;

    const themes = [
      { bg: "var(--color-olive)", text: "var(--color-cream)", tag: "rgba(247,244,239,0.65)", desc: "rgba(247,244,239,0.85)", linkClass: "text-link text-link--light" },
      { bg: "var(--color-cream)", text: "var(--color-dark)", tag: "var(--color-muted)", desc: "var(--color-muted)", linkClass: "text-link" },
      { bg: "var(--color-dark)", text: "var(--color-cream)", tag: "rgba(247,244,239,0.65)", desc: "rgba(247,244,239,0.85)", linkClass: "text-link text-link--light" }
    ];

    container.innerHTML = cats.map((cat, idx) => {
      const t = themes[idx % themes.length];
      const num = String(idx + 1).padStart(2, "0");
      const imgHtml = `
        <div class="editorial-split__image">
          <img src="${esc(productImage(cat.image_path))}" alt="${esc(cat.name)}" loading="lazy">
        </div>
      `;
      const bodyHtml = `
        <div class="editorial-split__body">
          <span class="section-tag" style="color: ${t.tag};">${num} — Category</span>
          <h2 class="section-title" style="color: ${t.text};">${esc(cat.name)}</h2>
          <p style="color: ${t.desc}; line-height: 1.6; max-width: 460px;">
            ${esc(cat.description || "Curated objects crafted for daily desk rituals.")}
          </p>
          <div>
            <a href="shop.html?category=${esc(cat.slug)}" class="${t.linkClass}">
              <span>Shop ${esc(cat.name)}</span>
              <span class="text-link__arrow">→</span>
            </a>
          </div>
        </div>
      `;
      return `
        <article class="editorial-split is-visible" id="${esc(cat.slug)}" style="background: ${t.bg}; color: ${t.text};">
          ${idx % 2 === 0 ? imgHtml + bodyHtml : bodyHtml + imgHtml}
        </article>
      `;
    }).join("");

    if (window.DeskSpaceUI) {
      window.DeskSpaceUI.initImageFade();
    }
  } catch (error) {
    console.warn("Could not load collections:", error.message);
  }
}

// ---------- Page startup ----------

async function init() {
  syncCartFromApi();

  if (document.querySelector("#login-form")) {
    initAuthPage();
  } else if (document.querySelector("#collections-list")) {
    await initCollectionsPage();
  } else if (document.querySelector("#shop-products-grid")) {
    await initShopPage();
  } else if (document.querySelector("#pd-title")) {
    await initProductDetailPage();
  } else if (document.querySelector("#checkout-form")) {
    initCheckoutPage();
  } else if (document.querySelector("#acc-name")) {
    await initAccountPage();
  } else if (document.querySelector("#admin-products-tbody")) {
    await initAdminPage();
  }
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}