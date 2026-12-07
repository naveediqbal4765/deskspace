# DeskSpace — Project Workflow (Simple Guide)

Welcome to **DeskSpace**, an online store for stationery and desk accessories.  
This guide explains how every part of the project works together.

---

## 1. The Big Picture (4 Main Parts)

Think of DeskSpace like a real-life shop:

1. **Frontend (`frontend/`)** — *The Shop Window & Counter*  
   The web pages you see in your browser (`index.html`, `shop.html`, `cart.html`, `admin.html`). Built with **HTML, Tailwind CSS, and Vanilla JavaScript**.
2. **Backend (`backend/`)** — *The Shop Manager*  
   Built with **FastAPI (Python)**. It receives requests from the frontend, checks rules (like passwords and stock), and talks to the databases.
3. **PostgreSQL** — *The Permanent Filing Cabinet*  
   Stores permanent records: **users, categories, products, and completed orders**.
4. **Redis** — *The Temporary Shopping Basket*  
   A super-fast memory store that holds **active shopping carts** while a customer is still browsing.

```mermaid
flowchart LR
    User["Customer / Admin (Browser)"] -->|1. Clicks & Forms| FE["Frontend (HTML + JS)"]
    FE -->|2. HTTP Requests| BE["Backend (FastAPI)"]
    BE -->|3. Permanent Data| PG["PostgreSQL (Users, Products, Orders)"]
    BE -->|4. Fast Cart Data| RD["Redis (Active Carts)"]
```

---

## 2. How a Customer Shops (Step-by-Step)

### Step A: Browsing Products
1. You open `index.html`, `pages/shop.html`, or `pages/collections.html`.
2. `api.js` asks FastAPI: `GET /products` and `GET /categories`.
3. FastAPI reads the active products from **PostgreSQL** and sends them back.
4. The browser displays the cards and loads images from `frontend/assets/images/`.

### Step B: Signing In
1. You click the **Account** icon in the navbar → goes to `pages/login.html`.
2. You enter your email and password → `POST /auth/login`.
3. FastAPI checks your password using **Argon2** (a secure password hash).
4. If correct, FastAPI gives the browser a **JWT Token** (like a temporary VIP pass).
5. The browser saves this token in `localStorage` and sends it with future requests.

### Step C: Adding Items to Cart (Redis)
```mermaid
sequenceDiagram
    participant B as Browser
    participant API as FastAPI
    participant R as Redis
    B->>API: POST /customer/cart/items (with JWT)
    API->>R: Save product_id + quantity
    R-->>API: Saved!
    API-->>B: Updated Cart
```
- Your active cart lives in **Redis** on the server—not in PostgreSQL—so adding/removing items is instant.
- If you reload the page, `syncCartFromApi()` fetches your cart from Redis so nothing is lost.
- If you sign out, the browser clears its local cart copy so the next user doesn't see your items.

### Step D: Checkout (Cash on Delivery)
1. On `pages/checkout.html`, you enter your delivery name, phone, address, and city.
2. `api.js` sends `POST /customer/orders/checkout` to FastAPI.
3. FastAPI:
   - Reads your cart from **Redis**.
   - Checks real prices and stock in **PostgreSQL**.
   - Creates the order in **PostgreSQL**, subtracts stock, and **clears your Redis cart**.
4. You see your Order Confirmation number (e.g. `DS-2026-0042`), and it appears in `pages/account.html` under **My Orders**.

---

## 3. How the Admin Works (`pages/admin.html`)

- There is **no public link** to the Admin Dashboard in the navbar or footer.
- When an **admin** signs in on `pages/login.html`, the backend (`GET /auth/me`) says `role: "admin"`, and the browser automatically opens `pages/admin.html`.
- From `admin.html`, the admin can:
  - View live **Revenue, Orders, Active Products, and Low Stock** stats.
  - **Create, Edit, Activate, or Deactivate** Categories (`/admin/categories`).
  - **Create, Edit, Activate, or Deactivate** Products (`/admin/products`).
  - **Filter Orders** and update their status (`pending` → `confirmed` → `processing` → `shipped` → `delivered` / `cancelled`).

---

## 4. Where Everything Lives

```text
deskspace/
├── PROJECT_WORKFLOW.md        ← You are here!
├── frontend/
│   ├── index.html             ← Homepage
│   ├── pages/                 ← Shop, Collections, Product, Cart, Checkout, Login, Account, Admin
│   ├── js/
│   │   ├── ui.js              ← Animations, dark mode, cart drawer, custom dropdowns
│   │   └── api.js             ← Connects every page to FastAPI
│   └── assets/images/         ← Local category & product photos
└── backend/
    └── src/deskspace_backend/
        ├── main.py            ← FastAPI app, CORS, Redis startup
        ├── core/config.py     ← Settings (.env, DB, Redis, JWT)
        ├── database.py        ← PostgreSQL connection
        ├── models/            ← Database tables (SQLModel)
        ├── schemas/           ← Request/Response shapes (Pydantic)
        ├── services/          ← Business logic (cart, checkout, auth)
        └── routers/           ← API endpoints (public, customer, admin)
```
