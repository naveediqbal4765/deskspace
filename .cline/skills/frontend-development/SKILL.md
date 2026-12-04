
---
name: frontend-development
description: Build and maintain DeskSpace's frontend using semantic HTML5, Tailwind CSS, and vanilla JavaScript. Use when creating storefront pages, customer dashboards, admin dashboards, responsive layouts, forms, UI components, or frontend API integration.
---

# Frontend Development — DeskSpace

## 1. Purpose

Build a responsive, accessible, maintainable frontend for DeskSpace.

The frontend consists of:

1. Public storefront.
2. Customer dashboard.
3. Admin dashboard.

Follow all project rules in `.clinerules/`.

Follow mandatory TDD wherever frontend behavior can be tested.

## 2. Technology Restrictions

Use:

- HTML5
- Tailwind CSS
- Vanilla JavaScript

Do not introduce:

- React
- Vue
- Angular
- jQuery
- Another CSS framework

Use the Tailwind CLI build process.

Never use the Tailwind Play CDN.

## 3. Frontend Architecture

Follow the existing project structure:

- `index.html`: Public storefront entry page.
- `pages/`: Additional HTML pages.
- `css/`: Generated CSS and custom styles where necessary.
- `js/`: JavaScript modules.
- `assets/images/`: Product and interface images.
- `assets/icons/`: Icons and other visual assets.

Inspect the existing structure before creating files.

Keep reusable JavaScript separate from page-specific functionality.

Avoid putting all application logic into one JavaScript file.

## 4. Design Principles

DeskSpace should look like a professional stationery and desk accessories store.

Prioritize:

- Clear visual hierarchy.
- Consistent spacing.
- Readable typography.
- Responsive layouts.
- Consistent colors.
- Reusable interface patterns.
- Simple navigation.
- Clear product presentation.
- Accessible forms and controls.

Avoid unnecessary animations, excessive gradients, and cluttered layouts.

Do not invent a new visual identity for every page.

Maintain a consistent design system.

## 5. Responsive Design

Support:

- Mobile phones.
- Tablets.
- Desktop screens.

Use responsive Tailwind utility classes.

Check:

- Navigation behavior.
- Product grid layout.
- Dashboard sidebars.
- Forms.
- Tables.
- Dialogs and overlays.
- Buttons and touch targets.

Do not assume the interface will only be used on desktop.

## 6. HTML Standards

- Use semantic HTML5.
- Use meaningful page titles.
- Use appropriate headings.
- Use buttons for actions.
- Use links for navigation.
- Associate form labels with their inputs.
- Add meaningful alt text to informative images.
- Use appropriate input types.
- Keep markup readable.
- Avoid unnecessary nesting.

## 7. Tailwind CSS Standards

- Use Tailwind utility classes.
- Reuse consistent styling patterns.
- Avoid unnecessary arbitrary values.
- Use responsive utility variants.
- Keep generated CSS out of hand-edited source files.
- Do not use inline style attributes unless a dynamic value genuinely requires them.
- Keep custom CSS minimal.

## 8. JavaScript Standards

- Use modern vanilla JavaScript.
- Prefer const; use let when reassignment is required.
- Avoid var.
- Use camelCase naming.
- Use modules where appropriate.
- Use async/await for API requests.
- Separate API communication from UI rendering.
- Keep functions small and focused.
- Handle errors explicitly.
- Avoid unnecessary global variables.

Do not add a frontend framework.

## 9. API Integration

The frontend communicates with FastAPI through HTTP APIs.

- Keep the API base URL configurable.
- Use a shared API utility where appropriate.
- Handle loading, success, empty, and error states.
- Handle HTTP status codes correctly.
- Avoid duplicating request logic.
- Do not trust frontend validation.
- Do not calculate authoritative prices or shipping fees in the browser.

For cookie-based authentication:

- Use credentials appropriately in fetch requests.
- Never read HttpOnly authentication cookies from JavaScript.
- Never place access or refresh tokens in localStorage or sessionStorage.
- Handle expired sessions and authentication failures safely.

## 10. Security

- Treat all user-controlled data as untrusted.
- Never render untrusted input using unsafe innerHTML.
- Prefer textContent for displaying user-provided text.
- Avoid unsafe DOM construction.
- Never expose secrets in frontend files.
- Do not rely on hidden buttons or frontend role checks for authorization.
- The backend must enforce permissions.
- Do not expose internal API errors directly to users.

## 11. Product Display

Product cards should display relevant information:

- Product image.
- Product name.
- Price.
- Availability or stock indication where appropriate.
- Product details link.
- Add-to-cart action where appropriate.

Product image paths should use the relative paths stored in PostgreSQL.

Do not invent product prices or stock quantities.

## 12. Cart Behavior

Redis is managed by the backend.

The frontend must communicate with cart API endpoints.

- Support adding products.
- Support quantity changes.
- Support removing products.
- Display the current cart.
- Display loading and error states.
- Refresh cart data when appropriate.
- Never treat browser cart data as authoritative.

The backend recalculates prices and shipping at checkout.

## 13. Authentication Interfaces

Provide appropriate interfaces for:

- Registration.
- Login.
- Logout.
- Session expiration.
- Customer profile.
- Customer addresses.

Do not expose password or token information.

Provide clear validation feedback without revealing sensitive authentication details.

## 14. Testing

Test frontend behavior where practical.

Cover:

- Form validation.
- API request handling.
- Loading states.
- Empty states.
- Error states.
- Product rendering.
- Cart interactions.
- Authentication behavior.
- Responsive layout behavior.

Use the existing test setup if available.

Do not introduce a testing framework without explaining the need and obtaining approval.

## 15. Accessibility

- Use semantic elements.
- Ensure keyboard navigation.
- Provide visible focus states.
- Associate labels with inputs.
- Provide accessible button names.
- Maintain sufficient color contrast.
- Do not communicate important information through color alone.
- Use appropriate ARIA attributes when necessary.

## 16. Completion Report

After frontend work, report:

- Pages and components changed.
- JavaScript functionality added.
- API integrations affected.
- Responsive behavior checked.
- Accessibility considerations.
- Tests executed and actual results.
- Remaining limitations.
