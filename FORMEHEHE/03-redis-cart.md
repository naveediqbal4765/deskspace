# 03 — How Redis Cart Works

In DeskSpace, **PostgreSQL** stores permanent data (users, products, orders), while **Redis** stores **active shopping carts**.

---

## 1. Starting & Closing Redis (`main.py`)

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    redis_client = aioredis.from_url(
        settings.redis_url,
        decode_responses=True,
    )
    app.state.redis = redis_client
    yield
    await redis_client.aclose()
```
- **`lifespan`**: Runs once when FastAPI starts and once when it shuts down.
- **`aioredis.from_url(...)`**: Connects to Redis using `REDIS_URL` from `.env`.
- **`decode_responses=True`**: Returns Python `str` instead of raw `bytes`.
- **`app.state.redis`**: Stores the shared Redis client on the FastAPI app so any route can access it via `request.app.state.redis`.

---

## 2. How Cart Data Is Stored in Redis

- Each customer's cart is stored in Redis under a key tied to their `user.id` (e.g. `cart:<user_id>`).
- Inside Redis, we only store `{ product_id: quantity }`.
- **Why?** Prices and stock can change! When you call `GET /customer/cart`, FastAPI:
  1. Reads `{ product_id: quantity }` from **Redis**.
  2. Looks up the **current** `name`, `sku`, `unit_price`, and `stock_quantity` from **PostgreSQL**.
  3. Computes `line_total` and `subtotal` fresh on the server.

---

## 3. Cart Endpoints (`routers/customer/cart.py`)

| Method & Path | What It Does |
| :--- | :--- |
| `GET /customer/cart` | Reads Redis cart + enriches with live PostgreSQL prices/stock. |
| `POST /customer/cart/items` | Adds `product_id` + `quantity` to Redis (validates stock in PostgreSQL first). |
| `PATCH /customer/cart/items/{product_id}` | Sets an exact new `quantity` in Redis. |
| `DELETE /customer/cart/items/{product_id}` | Removes one item from Redis. |
| `DELETE /customer/cart` | Clears the entire Redis cart. |

---

## 4. What Happens at Checkout (`POST /customer/orders/checkout`)

1. Reads the customer's cart from **Redis**.
2. Re-verifies every product's price and stock in **PostgreSQL** inside a database transaction.
3. Creates the `Order` and `OrderItem` rows in **PostgreSQL** and subtracts `stock_quantity`.
4. **Only after PostgreSQL commits**, deletes the customer's cart from **Redis**.
