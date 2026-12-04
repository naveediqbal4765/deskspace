
---
name: application-security
description: Apply security best practices to DeskSpace's e-commerce application. Use when implementing or reviewing authentication, authorization, password handling, JWTs, cookies, CSRF, input validation, API security, frontend security, secrets, dependencies, or security tests.
---

# Application Security — DeskSpace

## 1. Purpose

Apply security practices consistently across the DeskSpace application.

Security is a requirement, not an optional improvement. Never assume that frontend restrictions, hidden buttons, or client-side validation provide real security.

The backend is the authority for authentication, authorization, validation, inventory, pricing, and order operations.

Never claim that the application is completely secure. Identify limitations and remaining risks honestly.

## 2. Password Security

- Use Argon2id for password hashing.
- Store only password hashes, never plaintext passwords.
- Never log passwords or password hashes.
- Verify passwords using the password-hashing library's verification function.
- Never implement custom cryptographic algorithms.
- Never use MD5, SHA-1, or plain SHA-256 as password hashing.
- Apply reasonable password length and strength validation.
- Avoid arbitrary password composition rules that provide little security.
- Return generic login errors so account existence is not unnecessarily disclosed.
- Never return password hashes in API responses.

## 3. JWT Authentication

DeskSpace uses:

- Access token lifetime: 15 minutes.
- Refresh token lifetime: 7 days.
- Refresh token rotation.
- Refresh token revocation.
- PostgreSQL `auth_sessions` records.

Rules:

- Sign tokens using a securely configured secret or key.
- Read signing secrets from environment variables.
- Never hardcode production secrets.
- Validate token signature, expiration, and required claims.
- Validate token type so access tokens cannot be used as refresh tokens and vice versa.
- Include only necessary claims.
- Never include passwords, password hashes, or sensitive personal information in JWT payloads.
- Remember that JWT payloads are signed, not encrypted.
- Rotate refresh tokens when they are used.
- Revoke old refresh tokens after rotation.
- Store refresh token hashes in PostgreSQL rather than raw refresh tokens.
- Reject expired, revoked, malformed, and invalid tokens.
- Handle refresh token reuse according to the session-revocation policy.
- Never trust a user ID or role supplied by the frontend when the authenticated identity can be derived from the verified token.

Do not invent token claims or authentication behavior. Inspect the existing implementation and project rules first.

## 4. Browser Cookie Security

Authentication tokens must not be stored in:

- localStorage
- sessionStorage
- JavaScript-accessible persistent storage

Use appropriately configured cookies.

Production cookie requirements:

- `HttpOnly`
- `Secure`
- Appropriate `SameSite` policy
- Appropriate `Path`
- Restrictive domain configuration where applicable
- Reasonable expiration

Important:

- HttpOnly prevents JavaScript from reading the cookie, but does not independently prevent CSRF.
- Implement CSRF protection for state-changing requests when using cookie-based authentication.
- Validate CSRF tokens and/or enforce an appropriate origin-checking strategy.
- Never assume CORS alone prevents CSRF.
- Configure development and production cookie behavior deliberately.
- Do not weaken production security to make local development easier.

## 5. Authorization and Access Control

DeskSpace has two roles:

- Customer
- Admin

Rules:

- Enforce authorization on the backend.
- Never rely on frontend visibility or disabled buttons for access control.
- Customers can access only their own profiles, addresses, and orders.
- Customers cannot access administrative endpoints.
- Admin endpoints must require an authenticated admin.
- Verify ownership whenever an operation references a customer-owned resource.
- Prevent insecure direct object reference (IDOR) vulnerabilities.
- Do not trust role values or ownership IDs sent in request bodies.
- Use centralized authorization dependencies or services where appropriate.
- Apply authorization checks to every relevant endpoint.

Write tests for both permitted and forbidden access.

## 6. Input Validation and Data Integrity

- Validate all external input using Pydantic schemas.
- Validate request path parameters, query parameters, and request bodies.
- Apply length, range, format, and type constraints.
- Reject invalid or unexpected input.
- Do not expose internal database models directly as unrestricted request schemas.
- Use separate create, update, and response schemas where appropriate.
- Prevent mass-assignment vulnerabilities.
- Explicitly choose which fields customers and admins may modify.
- Never allow customers to set their own role, order status, payment status, or administrative fields.
- Validate product IDs and quantities during checkout.
- Recalculate prices and shipping fees using trusted server-side data.
- Recheck product availability and stock during checkout.
- Never trust cart prices supplied by the browser or Redis data without validating against PostgreSQL.

## 7. SQL and Database Security

- Use SQLModel/SQLAlchemy parameterized queries.
- Never construct SQL statements by concatenating untrusted input.
- Avoid raw SQL unless necessary and safely parameterized.
- Use database transactions for critical operations.
- Enforce important integrity rules at the database level where appropriate.
- Use least-privilege database credentials.
- Never expose database credentials or connection strings.
- Do not disable database constraints to make tests pass.
- Do not run destructive database commands without explicit approval.

## 8. Frontend Security

- Treat all user-controlled content as untrusted.
- Avoid inserting untrusted strings through `innerHTML`.
- Prefer `textContent` and safe DOM APIs.
- If HTML rendering is genuinely necessary, use a reputable sanitizer and an explicitly reviewed approach.
- Never build executable JavaScript from user-controlled strings.
- Never use `eval()` or the `Function` constructor for dynamic user input.
- Validate forms on the frontend for usability, but always validate again on the backend.
- Do not expose secrets, private API keys, or authentication tokens in frontend files.
- Do not put sensitive data in URLs.
- Do not assume that hiding an admin control makes its API endpoint inaccessible.

## 9. CORS and HTTP Security

- Configure CORS with explicitly approved frontend origins.
- Do not use wildcard origins with credentialed requests.
- Allow only required HTTP methods and headers.
- Do not treat CORS as an authentication or authorization mechanism.
- Use HTTPS in production.
- Configure appropriate security headers where supported by the application architecture.
- Avoid exposing stack traces and internal exception details to clients.
- Return safe, consistent error responses.

## 10. Secrets and Environment Configuration

- Keep secrets in environment variables or an approved secrets manager.
- Keep `.env` out of Git.
- Maintain `.env.example` with placeholder values only.
- Never commit real passwords, JWT secrets, database credentials, or API keys.
- Do not print secrets in terminal output, logs, test reports, or error messages.
- Use separate credentials for development, testing, and production.
- Never reuse development secrets in production.
- If a secret is exposed, recommend rotating it immediately.

## 11. Rate Limiting and Abuse Prevention

Consider rate limiting for:

- Login attempts
- Registration
- Password-related endpoints
- Token refresh
- Other sensitive or expensive operations

Additional rules:

- Do not install a rate-limiting dependency without approval.
- Inspect the current architecture before selecting a solution.
- Do not claim brute-force protection exists unless it has been implemented and tested.
- Consider request-size limits and abuse of expensive endpoints.
- Avoid account-lockout designs that allow attackers to deny service to legitimate users.

## 12. Logging and Error Handling

- Log security-relevant events where appropriate.
- Never log passwords, raw tokens, session secrets, or sensitive personal data.
- Avoid returning internal exception messages to clients.
- Record sufficient diagnostic information without exposing secrets.
- Do not silently ignore authentication or authorization failures.
- Avoid logging sensitive request bodies.
- Keep production error responses generic while retaining useful internal diagnostics.

## 13. Dependency Security

- Prefer maintained and reputable packages.
- Avoid unnecessary dependencies.
- Verify package names and documentation before installation.
- Never assume a package or API exists.
- Check compatibility with the project's Python and dependency versions.
- Do not upgrade or replace dependencies without approval.
- Investigate known vulnerabilities in relevant dependencies.
- Do not claim dependencies are vulnerability-free without evidence.

## 14. Required Security Tests

Write tests before implementation according to the project's mandatory TDD workflow.

At minimum, cover applicable cases:

### Passwords
- Passwords are stored as hashes.
- Correct passwords verify successfully.
- Incorrect passwords fail verification.
- Password hashes never appear in API responses.

### Authentication
- Valid access tokens are accepted.
- Expired tokens are rejected.
- Invalid signatures are rejected.
- Invalid token types are rejected.
- Revoked refresh tokens are rejected.
- Refresh token rotation invalidates the previous token.
- Refresh token reuse follows the defined revocation policy.

### Cookies and CSRF
- Authentication cookies have the intended attributes.
- State-changing requests enforce the chosen CSRF/origin protection.
- Missing or invalid CSRF protection is rejected where required.

### Authorization
- Unauthenticated users cannot access protected endpoints.
- Customers cannot access admin endpoints.
- Customers cannot read or modify another customer's resources.
- Admins can perform only the intended administrative operations.
- Customers cannot assign themselves admin privileges.

### Input and business logic
- Invalid input is rejected.
- Unexpected fields cannot modify protected properties.
- Client-supplied prices are ignored or rejected.
- Checkout rechecks stock and prices.
- Invalid quantities cannot bypass business rules.

### Frontend and API security
- Untrusted content is rendered safely.
- Sensitive values are not exposed in API responses.
- Error responses do not reveal stack traces or secrets.
- CORS behavior matches the approved configuration.

Do not weaken or delete tests to make the implementation pass.

## 15. Security Review Workflow

Before changing security-sensitive code:

1. Inspect the relevant files and existing architecture.
2. Identify the asset, endpoint, data, or operation being protected.
3. Identify relevant threats and trust boundaries.
4. Explain the proposed change before substantial implementation.
5. Write tests demonstrating the required security behavior.
6. Run tests and confirm expected failures.
7. Implement the smallest secure solution.
8. Run the tests again.
9. Review the change for unintended security regressions.
10. Report what was tested and what remains unverified.

Never silently change authentication behavior, token lifetimes, authorization rules, cookie policy, or security dependencies.

## 16. Final Security Principles

- Backend enforcement is mandatory.
- Client input is never inherently trustworthy.
- Authentication and authorization are separate checks.
- Least privilege is preferred.
- Fail securely when validation or authorization fails.
- Do not invent security features.
- Do not claim security guarantees without evidence.
- Ask before adding dependencies or changing established architecture.
- Follow all DeskSpace project rules and the mandatory TDD workflow.
