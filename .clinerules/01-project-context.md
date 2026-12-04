
# DeskSpace — Project Context

## 1. Project Overview

DeskSpace is a full-stack e-commerce web application for selling stationery and desk accessories.

The application has three interfaces:

1. Public storefront — visitors can browse products and categories.
2. Customer dashboard — registered customers can manage their profiles, addresses, carts, and orders.
3. Admin dashboard — administrators can manage products, categories, inventory, customers, orders, and sales statistics.

## 2. Technology Stack

Use only the following technologies unless the project owner explicitly approves a change.

### Backend
- Python
- FastAPI
- SQLModel
- Pydantic
- PostgreSQL
- Redis
- Alembic
- JWT authentication
- Argon2id password hashing

### Frontend
- HTML5
- Tailwind CSS
- Vanilla JavaScript

### Development Tools
- Docker
- Docker Compose
- uv
- Git and GitHub
- DBeaver
- Swagger UI
- Postman
- Pytest
- HTTPX
- Ruff
- Coverage.py

Do not introduce React, Vue, or another frontend framework.

Use Tailwind CSS through its CLI build process. Do not use the Tailwind Play CDN.

## 3. Architecture

Keep responsibilities separated:

- Routers handle HTTP requests and responses.
- Schemas handle request and response validation.
- Models define database structures.
- Services contain business logic.
- Database modules manage database connections and sessions.
- Core modules contain security, configuration, and shared infrastructure.
- Frontend JavaScript handles browser interactions and API communication.

Do not put the entire application into one file.

## 4. Database Decisions

PostgreSQL is the permanent source of truth.

Initial tables:

- users
- categories
- products
- addresses
- orders
- order_items
- auth_sessions
- store_settings

Important decisions:

- Do not create cart or cart_items tables in PostgreSQL.
- Redis is exclusively responsible for active cart storage.
- Use SQLModel for ORM models.
- Use Alembic for database migrations.
- Use Decimal/Numeric for monetary values, never float.
- Preserve product name and unit price in order_items at purchase time.
- Use database transactions for checkout and stock updates.

## 5. Redis Cart Rules

- Redis stores active customer carts.
- Do not duplicate active cart storage in PostgreSQL.
- Configure Redis persistence.
- Recheck product prices and stock against PostgreSQL during checkout.
- Reduce stock only after a successful checkout transaction.
- Clear the Redis cart only after the order transaction commits successfully.

## 6. Authentication and Authorization

- Hash passwords using Argon2id.
- Never store plaintext passwords.
- Use JWT access tokens with a 15-minute lifetime.
- Use refresh tokens with a 7-day lifetime.
- Rotate and revoke refresh tokens.
- Store hashed refresh-token records in PostgreSQL auth_sessions.
- Use Secure, HttpOnly cookies and appropriate SameSite/CSRF protections for browser authentication.
- Support Customer and Admin roles.
- Enforce authorization on the backend.
- Customers must only access their own protected resources.
- Never trust frontend role checks as authorization.

JWT payloads are signed, not encrypted. Never put passwords, secrets, or sensitive personal information in JWT payloads.

## 7. Store Rules

Product categories:

1. Notebooks & Journals
2. Writing Supplies
3. Desk Organizers
4. Desk Accessories
5. Office Essentials

Initial product model:

- One price per product.
- One stock quantity per product.
- No product variations initially.

Checkout:

- Customers must register or log in before checkout.
- Cash on Delivery is the only initial payment method.
- Orders have three initial statuses: Pending, Delivered, Cancelled.
- Payment status is separate: Unpaid or Paid.
- COD orders begin as Unpaid.

Shipping:

- Orders below Rs. 5,000 have a Rs. 200 shipping fee.
- Orders of Rs. 5,000 or more receive free shipping.
- Shipping settings must be configurable through store_settings.
- Calculate shipping using the subtotal before shipping.

## 8. Product Images

For the initial version:

- Product image files live in the frontend assets directory.
- PostgreSQL stores relative image paths.
- Example: assets/images/notebook.jpg
- Do not implement arbitrary admin image uploads unless explicitly requested.

## 9. Development Environment

- The project runs locally using Docker Compose.
- Keep configuration and secrets in environment variables.
- Never commit .env files containing real credentials.
- Provide a .env.example with placeholder values.
- Use uv for Python dependency management.
- Use Git for version control.

## 10. Non-Negotiable Development Rules

- Follow the existing architecture and technology decisions.
- Do not introduce new dependencies without explaining why they are needed.
- Do not silently change project requirements.
- Do not invent API endpoints, database fields, library methods, or configuration options.
- Inspect existing files before modifying them.
- Avoid modifying unrelated files.
- Never overwrite existing work without inspecting it first.
- Ask for approval before destructive operations.
- Keep implementations simple and understandable.
- Explain important technical decisions.
- Never claim a command or test succeeded unless it was actually executed.
