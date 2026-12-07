# 01 — Architecture & Folder Structure (Why Everything Is Separated)

If you put an entire e-commerce backend into one file (`main.py`), it quickly becomes thousands of lines long and impossible to debug.  
DeskSpace separates responsibilities into clean layers so each folder has **one job**.

---

## 1. How an API Request Flows

```mermaid
flowchart LR
    A["1. Browser (api.js)"] --> B["2. Router (routers/)"]
    B --> C["3. Schema (schemas/)"]
    C --> D["4. Service (services/)"]
    D --> E["5. Model / DB (models/ + database.py)"]
    D --> F["6. Redis (app.state.redis)"]
```

1. **Router (`routers/`)**: Receives the HTTP request (`GET`, `POST`, `PATCH`, `DELETE`), checks auth via `dependencies.py`, and returns the HTTP response.
2. **Schema (`schemas/`)**: Validates incoming JSON (e.g. "is `price > 0`?") and shapes the outgoing JSON.
3. **Service (`services/`)**: Contains the **business logic** (e.g. checking stock, calculating order totals, updating Redis cart, committing DB transactions).
4. **Model (`models/`)**: Defines the **PostgreSQL tables** using SQLModel.
5. **Database (`database.py`)**: Creates the SQLAlchemy/SQLModel `engine` and gives each request a `Session` (`get_session()`).
6. **Core (`core/`)**: Shared infrastructure used everywhere — `config.py` (reads `.env` settings) and `security.py` (Argon2 + JWT).

---

## 2. Why We Separated Each Folder

| Folder / File | What It Does | Why It's Separate |
| :--- | :--- | :--- |
| `main.py` | Starts FastAPI, CORS, Redis `lifespan`, logging middleware, and mounts routers. | Entry point only; no business logic or SQL queries here. |
| `core/config.py` | Loads `.env` (`database_url`, `redis_url`, `jwt_secret_key`, `cors_origins`). | One single source of truth for settings across the whole app. |
| `core/security.py` | Hashes passwords (Argon2) and signs/verifies JWT tokens. | Keeps cryptography isolated and easy to audit. |
| `database.py` | Manages the PostgreSQL `engine` and `get_session()` generator. | Ensures every request opens and closes its DB session safely. |
| `dependencies.py` | `SessionDep`, `get_current_user`, `get_current_customer`, `get_current_admin`. | Reusable route guards so routers don't repeat auth checks. |
| `models/` | `User`, `Category`, `Product`, `Order`, `OrderItem`, etc. | Defines exact database columns, types, and relationships. |
| `schemas/` | `ProductCreate`, `ProductResponse`, `OrderCreate`, `CartResponse`, etc. | Separates **API input/output** from **DB tables** (e.g., `UserResponse` never exposes `password_hash`). |
| `services/` | `auth.py`, `cart.py`, `checkout.py`, `product.py`, `category.py`, `order.py`. | Keeps complex logic (like checkout transactions) testable without HTTP. |
| `routers/` | Public (`products.py`, `categories.py`), `customer/`, `admin/`, `auth.py`. | Clean URL organization matching who is allowed to call each endpoint. |
