
---
name: fastapi-backend
description: Build and maintain DeskSpace's FastAPI backend using Python, SQLModel, Pydantic, PostgreSQL, Redis, JWT authentication, and a layered architecture. Use when implementing or modifying backend APIs, services, dependencies, schemas, authentication, or business logic.
---

# FastAPI Backend Development — DeskSpace

## 1. Purpose

You are responsible for backend development in DeskSpace.

Build a maintainable, secure, testable REST API using FastAPI and Python.

Follow all project rules in `.clinerules/`.

Mandatory TDD applies to every feature and bug fix.

## 2. Technology Restrictions

Use:

- Python
- FastAPI
- SQLModel
- Pydantic
- PostgreSQL
- Redis
- Alembic
- Pytest
- HTTPX
- uv

Do not introduce another backend framework or ORM.

## 3. Backend Architecture

Follow the existing project architecture:

- `models/`: SQLModel database models.
- `schemas/`: Request and response validation models.
- `routers/`: HTTP endpoints.
- `services/`: Business logic.
- `core/`: Configuration, authentication, security, and shared infrastructure.
- `database.py`: Database engine and session management.
- `main.py`: FastAPI application entry point.

Do not force this structure if the existing repository has an established equivalent. Inspect before creating files.

## 4. API Development

When implementing an endpoint:

1. Understand its expected behavior.
2. Inspect related models, schemas, services, and routers.
3. Identify validation and authorization requirements.
4. Write tests first.
5. Demonstrate the expected failing tests.
6. Implement the minimum required behavior.
7. Run tests.
8. Refactor and test again.

Use:

- APIRouter for endpoint organization.
- Dependency injection for shared dependencies.
- Explicit request and response schemas.
- Appropriate HTTP methods and status codes.
- Response models where appropriate.
- Consistent error handling.

Keep route handlers thin. Business logic belongs in services.

## 5. Database Interaction

- Use SQLModel for ORM operations.
- Use PostgreSQL as the permanent source of truth.
- Use dependency-injected database sessions.
- Use transactions for operations involving multiple related database changes.
- Avoid N+1 query problems.
- Use appropriate indexes and constraints.
- Use Decimal/Numeric for money.
- Use Alembic for schema migrations.

Never create PostgreSQL cart or cart_items tables.

Redis exclusively stores active carts.

## 6. Business Logic

Keep business rules in backend services.

Important DeskSpace rules:

- Customers must authenticate before checkout.
- Public product browsing does not require authentication.
- Only administrators can manage products, categories, inventory, and store settings.
- Customers can only access their own addresses and orders.
- Product stock decreases only after successful checkout.
- Checkout must recheck current prices and stock from PostgreSQL.
- Order items preserve product names and unit prices at purchase time.
- COD orders begin with payment status Unpaid.
- Shipping below Rs. 5,000 costs Rs. 200.
- Shipping at or above Rs. 5,000 is free.
- Shipping configuration must be read from store_settings.

Never trust values supplied by the browser for product prices, shipping fees, roles, or ownership.

## 7. Authentication and Security

- Hash passwords with Argon2id.
- Never store plaintext passwords.
- Use JWT access tokens with a 15-minute lifetime.
- Use refresh tokens with a 7-day lifetime.
- Rotate refresh tokens.
- Store hashed refresh-token records in auth_sessions.
- Implement token revocation.
- Use Secure and HttpOnly cookies for browser authentication.
- Implement appropriate SameSite and CSRF protections.
- Validate JWT signatures, expiration, issuer, audience, and relevant claims as appropriate.
- Enforce authorization on the server.

Never expose passwords, password hashes, tokens, or internal authentication details in API responses.

## 8. Redis Integration

Use Redis exclusively for active cart storage.

- Keep Redis connection management centralized.
- Avoid creating a new Redis connection for every request.
- Handle unavailable Redis connections appropriately.
- Validate cart quantities.
- Do not trust stored cart prices during checkout.
- Revalidate products against PostgreSQL.

Clear the Redis cart only after the checkout database transaction successfully commits.

## 9. Error Handling

- Return appropriate HTTP status codes.
- Use FastAPI's HTTPException where appropriate.
- Avoid exposing stack traces or internal database errors to clients.
- Log useful diagnostic information without sensitive data.
- Do not silently swallow exceptions.
- Handle expected business errors explicitly.

## 10. Testing Requirements

Use Pytest and HTTPX.

Test:

- Successful requests.
- Invalid request bodies.
- Missing resources.
- Duplicate records.
- Authentication failures.
- Authorization failures.
- Customer ownership restrictions.
- Database constraints.
- Transaction rollbacks.
- Redis failures where relevant.

Do not claim a test passed unless it was executed.

## 11. Code Quality

- Use Python type hints.
- Follow PEP 8.
- Use Ruff.
- Prefer small, focused functions.
- Avoid unnecessary abstractions.
- Avoid circular imports.
- Use explicit imports.
- Keep business logic out of routers.
- Do not introduce dependencies without approval.

## 12. Documentation and Verification

When unfamiliar behavior is involved:

- Check official FastAPI documentation.
- Check official SQLModel documentation.
- Check relevant Pydantic documentation.
- Verify installed library versions and APIs.

Never invent function names, configuration settings, or library behavior.

After completing a task, report:

- Files created or modified.
- Tests written.
- RED, GREEN, and REFACTOR results.
- Commands executed.
- Remaining limitations.
