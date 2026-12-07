# DeskSpace

**DeskSpace** is a full-stack e-commerce web application for stationery and desk accessories, built with **FastAPI**, **SQLModel**, **PostgreSQL**, **Redis**, **HTML5**, **Tailwind CSS**, and **Vanilla JavaScript**.

---

## Architecture & Tech Stack

- **Backend**: Python, FastAPI, SQLModel, Pydantic, Alembic, Argon2id (`pwdlib[argon2]`), PyJWT
- **Databases**:
  - **PostgreSQL**: Permanent source of truth for users, categories, products, orders, and order items.
  - **Redis**: In-memory store for active customer shopping carts.
- **Frontend**: HTML5, Tailwind CSS, Vanilla JavaScript (`frontend/js/ui.js` for UI/animations, `frontend/js/api.js` for API integration).

---

## Application Workflow

### 1. Request Lifecycle (Backend)
1. **Routers (`routers/`)** receive HTTP requests (`GET`, `POST`, `PATCH`, `DELETE`) and enforce role-based access via `dependencies.py` (`get_current_user`, `get_current_customer`, `get_current_admin`).
2. **Schemas (`schemas/`)** validate request payloads and serialize response data.
3. **Services (`services/`)** execute business logic, stock checks, and database transactions.
4. **Models (`models/`) & `database.py`** map SQLModel entities to PostgreSQL tables.

### 2. Authentication (JWT + Argon2id)
- Passwords are hashed on registration (`POST /auth/register`) using Argon2id and verified on login (`POST /auth/login`).
- On login, the API issues a signed JWT access token (`HS256`).
- The frontend stores the token in `localStorage` and sends `Authorization: Bearer <token>` on protected requests.
- `GET /auth/me` resolves the user's role (`customer` or `admin`) and routes them to `account.html` or `admin.html`.

### 3. Cart & Checkout (Redis + PostgreSQL)
- **Active Cart**: Stored in Redis per authenticated user (`/customer/cart`). Prices and stock are always looked up fresh from PostgreSQL on read.
- **Checkout (`POST /customer/orders/checkout`)**:
  1. Reads the customer's cart from Redis.
  2. Re-validates product availability, stock, and prices in PostgreSQL.
  3. Creates the `Order` and `OrderItem` records and deducts stock inside a PostgreSQL transaction.
  4. Clears the Redis cart only after the transaction commits.

### 4. Storefront & Admin Interfaces
- **Public Storefront**: `index.html`, `pages/shop.html`, `pages/collections.html`, `pages/product.html`
- **Customer Dashboard**: `pages/login.html`, `pages/account.html`, `pages/cart.html`, `pages/checkout.html` (Cash on Delivery)
- **Admin Dashboard**: `pages/admin.html` (accessible only when authenticated as `admin` — manages categories, products, inventory, and order statuses)

---

## Project Structure

```text
deskspace/
├── backend/
│   ├── alembic/                   # Database migrations
│   └── src/deskspace_backend/
│       ├── main.py                # FastAPI app, CORS, Redis lifespan, middleware
│       ├── core/                  # config.py (.env settings), security.py (Argon2 + JWT)
│       ├── database.py            # PostgreSQL engine & session dependency
│       ├── dependencies.py        # Auth & session dependencies
│       ├── models/                # SQLModel database tables
│       ├── schemas/               # Pydantic request/response schemas
│       ├── services/              # Business logic & transactions
│       └── routers/               # Public, customer, and admin endpoints
└── frontend/
    ├── index.html                 # Storefront homepage
    ├── pages/                     # Shop, Collections, Product, Cart, Checkout, Login, Account, Admin
    ├── js/                        # ui.js (UI/animations), api.js (backend integration)
    └── assets/images/             # Local product and category images
```
