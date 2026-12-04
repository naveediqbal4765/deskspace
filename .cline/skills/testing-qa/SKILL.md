
---
name: testing-qa
description: Design, write, execute, and maintain tests for DeskSpace. Use when implementing TDD workflows, testing FastAPI APIs, database operations, Redis cart behavior, checkout, authentication, frontend behavior, regression testing, or debugging test failures.
---

# Testing and Quality Assurance — DeskSpace

## 1. Purpose

Ensure DeskSpace behaves correctly, securely, and reliably.

Testing is mandatory for new features, bug fixes, and behavior changes.

Follow `.clinerules/02-tdd-workflow.md` and all other project rules.

## 2. Testing Stack

Use:

- Pytest
- HTTPX
- Coverage.py
- Ruff
- Appropriate isolated PostgreSQL test databases
- Isolated Redis test data

Do not introduce additional testing frameworks without explaining why and obtaining approval.

## 3. Mandatory TDD

Follow this sequence:

### RED
- Understand the requested behavior.
- Write tests before implementation.
- Run the tests.
- Confirm they fail for the expected reason.

### GREEN
- Implement the minimum required behavior.
- Run the tests again.
- Confirm they pass.

### REFACTOR
- Improve code quality without changing expected behavior.
- Run the tests again.
- Confirm they remain passing.

Never skip a stage without explicit approval.

## 4. Test Organization

Follow the existing test directory structure.

Prefer organizing tests by feature or component.

Use descriptive test names that explain expected behavior.

Examples:

- `test_customer_can_register`
- `test_customer_cannot_access_another_customers_order`
- `test_admin_can_create_product`
- `test_insufficient_stock_prevents_checkout`
- `test_failed_checkout_preserves_redis_cart`

Avoid vague names such as `test_function_1`.

## 5. API Testing

Use HTTPX with FastAPI's supported test client approach.

Test:

- Successful responses.
- Correct HTTP status codes.
- Invalid request bodies.
- Missing required fields.
- Invalid query parameters.
- Missing resources.
- Duplicate resources.
- Pagination.
- Error responses.
- Authentication requirements.
- Authorization requirements.

Verify response data, not only status codes.

## 6. Authentication Testing

Test:

- Successful registration.
- Duplicate email registration.
- Successful login.
- Incorrect password.
- Missing credentials.
- Expired access tokens.
- Invalid JWT signatures.
- Refresh token rotation.
- Refresh token revocation.
- Logout behavior.
- Cookie security attributes.
- CSRF protections where applicable.

Verify that plaintext passwords and raw tokens are never stored in the database.

## 7. Authorization Testing

Test:

- Unauthenticated users cannot access protected endpoints.
- Customers cannot access admin endpoints.
- Customers cannot modify another customer's profile or address.
- Customers cannot access another customer's orders.
- Administrators can access authorized management endpoints.
- Frontend role checks are never treated as security enforcement.

Test both allowed and denied access.

## 8. Database Testing

Test:

- Required fields.
- Data types.
- Unique constraints.
- Foreign keys.
- Relationships.
- Check constraints.
- Decimal precision.
- Transaction commits.
- Transaction rollbacks.
- Migration behavior.
- Concurrent operations where relevant.

Never use the production database for tests.

## 9. Redis Testing

Test:

- Cart creation.
- Adding items.
- Updating quantities.
- Removing items.
- Retrieving cart contents.
- Clearing carts.
- Expiration behavior.
- Invalid quantities.
- Redis connection failures.

Verify that different customers cannot access one another's carts.

## 10. Checkout Testing

Checkout requires particularly thorough testing.

Test:

- Successful COD checkout.
- Empty cart rejection.
- Unavailable product rejection.
- Insufficient stock rejection.
- Changed price handling.
- Correct subtotal.
- Shipping fee below Rs. 5,000.
- Free shipping at Rs. 5,000.
- Free shipping above Rs. 5,000.
- Correct order item snapshots.
- Stock reduction.
- Database transaction rollback.
- Redis cart preservation after failure.
- Redis cart clearing after successful commit.
- Concurrent checkout attempts.

Verify that prices and stock are always retrieved from PostgreSQL, not trusted from Redis or the browser.

## 11. Business Rule Testing

Test the following initial DeskSpace rules:

- Public product browsing requires no login.
- Checkout requires customer authentication.
- Product management requires administrator privileges.
- Customers can only access their own orders.
- Orders begin with Pending status.
- COD payment begins with Unpaid status.
- Orders below Rs. 5,000 have Rs. 200 shipping.
- Orders at or above Rs. 5,000 have free shipping.
- Stock decreases only after successful checkout.
- Historical order items retain purchase-time product names and prices.

## 12. Test Isolation

- Keep test data isolated.
- Use fixtures for reusable setup.
- Clean up test-created records.
- Avoid relying on test execution order.
- Do not share mutable test data unintentionally.
- Reset relevant Redis test keys.
- Ensure tests can run repeatedly.

## 13. Regression Testing

When fixing a bug:

1. Reproduce the bug.
2. Write a regression test.
3. Confirm the test fails before the fix.
4. Implement the fix.
5. Confirm the regression test passes.
6. Run related existing tests.

Never remove an existing test merely because it exposes a bug.

## 14. Test Failure Investigation

When a test fails:

1. Read the complete error output.
2. Identify whether the failure is in application code, test code, or environment setup.
3. Reproduce the failure.
4. Investigate the root cause.
5. Make the smallest appropriate correction.
6. Run the affected tests again.

Do not randomly modify unrelated code.

Do not hide failures with broad exception handling or unconditional test skips.

## 15. Coverage

Use Coverage.py to measure coverage when configured.

Prioritize testing:

- Authentication.
- Authorization.
- Checkout.
- Inventory.
- Payment status.
- Database transactions.
- Customer data access.

Coverage percentage alone does not prove correctness.

Do not write meaningless tests merely to increase coverage.

## 16. Quality Checks

Run relevant checks:

- Pytest.
- Ruff linting.
- Ruff formatting checks.
- Coverage reporting where appropriate.

Use commands supported by the actual project configuration.

Do not assume a command succeeded without checking its exit status and output.

## 17. Completion Report

Report:

- Tests added.
- Behaviors covered.
- RED results.
- GREEN results.
- REFACTOR results.
- Commands executed.
- Number of tests passed and failed.
- Coverage results when available.
- Remaining risks or untested behavior.

Never claim complete verification if some checks were not executed.
