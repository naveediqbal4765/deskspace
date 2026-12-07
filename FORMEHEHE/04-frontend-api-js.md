# 04 — Frontend `api.js` Explained

File: `frontend/js/api.js`  
This file connects all HTML pages to the FastAPI backend (`http://127.0.0.1:8000`).

---

## 1. Constants & Shared Helpers

```js
const API_URL = "http://127.0.0.1:8000";
const LOW_STOCK = 10;
```
- **`esc(text)`**: Escapes HTML special characters (`<`, `>`, `"`) before inserting API strings into `innerHTML` to prevent XSS.
- **`price(value)`**: Formats numbers into `Rs. 2,450`.
- **`statusLabel(status)`**: Turns `"pending"` or `"out_for_delivery"` into `"Pending"` / `"Out for delivery"`.
- **`getToken()` & `authHeaders()`**: Reads `deskspace_token` from `localStorage` and attaches `Authorization: Bearer <token>`.
- **`readApiError(response)`**: Reads FastAPI's `detail` error message (including Pydantic validation error arrays) so the user sees a clear toast message.
- **`productImage(path)`**: Resolves `/assets/images/...` relative to the frontend (`../assets/images/...` inside `pages/`, or `assets/images/...` at root).

---

## 2. Page-by-Page Functions

### `initAuthPage()` (`login.html`)
- **Sign In (`#login-form`)**: Sends `POST /auth/login` → saves `access_token` → calls `GET /auth/me` to get `role` (`customer` or `admin`) → redirects to `account.html` or `admin.html`.
- **Register (`#register-form`)**: Sends `POST /auth/register` → automatically logs in via `POST /auth/login` → redirects to `account.html`.

### `initShopPage()` (`shop.html`)
- Fetches `GET /categories` and `GET /products` in parallel (`Promise.all`).
- Builds category filter pills (`#shop-category-pills`) and the category dropdown (`#shop-category-select`), keeping both in sync with live search (`#shop-search-input`).
- Renders `.product-card` items and wires `Add to Cart` (`data-api-add`).

### `initCollectionsPage()` (`collections.html`)
- Fetches `GET /categories` and renders all 6 categories in alternating olive/cream/dark `.editorial-split` cards linking to `shop.html?category=<slug>`.

### `initProductDetailPage()` (`product.html`)
- Reads `?slug=` from the URL, fetches `GET /products/{slug}`, and populates the title, price, description, main image, and `Add to Cart` button.

### `syncCartFromApi()` & `addCartItem()` (All Pages)
- On every page load, if a JWT token exists, `syncCartFromApi()` calls `GET /customer/cart` and updates `DeskSpaceUI.cartState` so the cart stays synced with Redis across reloads.
- Clicking `Add to Cart` calls `POST /customer/cart/items` with `{ product_id, quantity }`.

### `initCheckoutPage()` (`checkout.html`)
- Reads `FormData` from `#checkout-form` (`delivery_full_name`, `delivery_phone`, `delivery_address_line`, `delivery_city`, `delivery_postal_code`).
- Sends `POST /customer/orders/checkout`, displays the returned `order_number`, and clears `localStorage.deskspace_cart`.

### `initAccountPage()` (`account.html`)
- Calls `GET /auth/me` and `GET /customer/orders` in parallel.
- Populates the Profile inputs (`name`, `email`, `role`) and the Orders table, with a `Details` button that opens `#order-detail-modal`.

### `initAdminPage()` (`admin.html`)
- Calls `GET /admin/categories`, `GET /admin/products`, and `GET /admin/orders` in parallel.
- Computes live Overview stats (`Total Revenue`, `Total Orders`, `Active Products`, `Low Stock`) and renders Recent Orders.
- Wires Create & Edit modals (`POST` / `PATCH`), `Activate` / `Deactivate` toggles (`DELETE` / `PATCH .../activate`), and Order Status updates (`PATCH /admin/orders/{id}/status`).

---

## 3. Startup Router (`init()`)

At the bottom of `api.js`, `init()` first runs `await syncCartFromApi()`, then checks which page element exists (`#login-form`, `#collections-list`, `#shop-products-grid`, `#pd-title`, `#checkout-form`, `#acc-name`, or `#admin-products-tbody`) and runs only that page's initializer.
