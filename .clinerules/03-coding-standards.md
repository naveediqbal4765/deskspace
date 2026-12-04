
# DeskSpace — Coding Standards

## 1. General Principles

- Write clean, readable, maintainable code.
- Prefer simple solutions over unnecessary abstractions.
- Use descriptive names for variables, functions, classes, and modules.
- Keep functions focused on one responsibility.
- Avoid duplicated logic.
- Add comments only when they explain non-obvious decisions.
- Do not add unnecessary dependencies.
- Follow existing project conventions when they are reasonable.
- Do not silently change the established architecture.

## 2. Python Standards

- Follow PEP 8.
- Use Ruff for linting and formatting.
- Use type hints for function parameters and return values.
- Use descriptive snake_case names for variables and functions.
- Use PascalCase for classes.
- Use UPPER_SNAKE_CASE for constants.
- Prefer explicit imports.
- Avoid wildcard imports.
- Avoid unnecessary global variables.
- Use pathlib for filesystem paths where appropriate.
- Use Decimal for monetary calculations.
- Handle exceptions explicitly.
- Do not use broad except Exception unless there is a clear reason.
- Never expose internal exception details to API clients.

## 3. FastAPI Standards

- Organize endpoints using APIRouter.
- Keep route handlers small.
- Move business logic into service modules.
- Use dependency injection for database sessions and shared dependencies.
- Define explicit request and response schemas.
- Set appropriate HTTP status codes.
- Use response_model where appropriate.
- Validate all untrusted input.
- Do not expose password hashes, refresh tokens, or internal database fields in API responses.
- Use consistent error response structures.
- Enforce authentication and authorization on the backend.

## 4. SQLModel and Database Standards

- Keep database models separate from API schemas.
- Use explicit relationships and foreign keys.
- Give database constraints meaningful names where appropriate.
- Use appropriate indexes for frequently queried fields.
- Use Numeric/Decimal for money.
- Avoid unnecessary database queries.
- Use eager loading when it prevents N+1 query problems.
- Keep database transactions in the appropriate service or unit-of-work boundary.
- Use Alembic migrations for schema changes.
- Never modify an existing migration that may already have been applied; create a new migration instead.

## 5. API Design Standards

- Use RESTful resource-oriented endpoints.
- Use appropriate HTTP methods:
  - GET: retrieve resources.
  - POST: create resources.
  - PATCH: partially update resources.
  - PUT: replace resources when appropriate.
  - DELETE: delete resources.
- Use plural resource names.
- Use consistent pagination for collection endpoints.
- Validate query parameters.
- Return appropriate HTTP status codes.
- Do not return unnecessary sensitive information.
- Document non-obvious API behavior.

## 6. Security Standards

- Never hardcode secrets, passwords, API keys, or database credentials.
- Read secrets from environment variables.
- Never commit real secrets.
- Hash passwords with Argon2id.
- Never log passwords, tokens, or sensitive authentication data.
- Validate JWT signatures, expiry, and relevant claims.
- Enforce authorization on every protected operation.
- Prevent customers from accessing or modifying another customer's resources.
- Protect cookie-based authentication against CSRF.
- Avoid SQL injection by using ORM/query parameters.
- Validate and safely handle user-provided data.
- Do not trust frontend validation as a security boundary.

## 7. JavaScript Standards

- Use modern vanilla JavaScript.
- Prefer const; use let when reassignment is required.
- Avoid var.
- Use descriptive camelCase names.
- Keep functions small and focused.
- Use async/await for asynchronous operations.
- Handle failed API requests explicitly.
- Avoid unnecessary global variables.
- Separate reusable utilities from page-specific logic.
- Do not insert untrusted user content using unsafe innerHTML.
- Escape or safely render user-controlled content.
- Keep API communication consistent across pages.

## 8. HTML Standards

- Use semantic HTML5 elements.
- Keep markup accessible.
- Use appropriate labels for form controls.
- Add meaningful alt text to informative images.
- Use buttons for actions and links for navigation.
- Avoid unnecessary nested elements.
- Keep page structure readable.

## 9. Tailwind CSS Standards

- Use Tailwind utility classes.
- Keep styling consistent across the application.
- Reuse common UI patterns where appropriate.
- Avoid excessive arbitrary values.
- Do not introduce another CSS framework.
- Use the configured Tailwind CLI build process.
- Do not use the Tailwind Play CDN.

## 10. Frontend and Backend Separation

- The frontend must communicate with the backend through HTTP APIs.
- Do not connect browser JavaScript directly to PostgreSQL or Redis.
- Never expose backend secrets to the browser.
- Treat all browser-submitted data as untrusted.
- Keep business rules on the backend.
- Do not duplicate critical business logic only in JavaScript.

## 11. Git and File Management

- Do not overwrite files without inspecting them.
- Do not modify unrelated files.
- Do not delete files unless required and approved.
- Keep commits focused and descriptive.
- Never commit .env files or other secrets.
- Do not automatically commit or push changes without approval.

## 12. Communication

Before making substantial changes:

1. Explain the intended approach.
2. Identify the files that will be affected.
3. Mention important risks or assumptions.
4. Follow the mandatory TDD workflow.

After making changes:

1. Summarize the implementation.
2. List modified and created files.
3. Show commands executed.
4. Report actual test results.
5. Mention anything that remains incomplete.
