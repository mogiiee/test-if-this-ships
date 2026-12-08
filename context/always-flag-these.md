# Always flag these

If the PR **literally introduces** one of these, post a finding. Do not stretch a nearby rule onto code that does not do this. Incomplete helpers are not these.

1. **Stub / missing logout** — empty, TODO, or not real site UI logout. Core always calls `logout()` then `close()`.
2. **`try/catch` in bridge helpers** — breaks `ErrorClassifier` (it matches on `error.message`). Let errors propagate unless the developer explicitly required a catch.
3. **Reading `originalRequest` in helpers** — use `details.*` / `details.payload.*` only.
4. **`throw new Error(...)`** for helper failures — use `AuditError(...)` instead.
5. **Invented defaults / guessed UI / unapproved status mappings**.
6. **Fragile Hyperbrowser selectors** — especially `locator('a, b, c').first()`. `.or()` is a strict-mode risk (can still match multiple elements). Prefer one selector, role/placeholder. `networkidle` is not "UI ready".
7. **Reading UI right after search/API** — settle, then network idle, then read.
8. **Wrong `VerifyResult` fields** — bad `exists` / `isRequestChanged` / `rescheduleAllowed` sends the job down the wrong create/change path.
9. **`REQ_OPT_NOT_FOUND` wrong key** — `invalid_field` and metadata key must match the Payload field name (e.g. `reasonCode`, not `reason`).
10. **Broken response contract** — wrong/missing fields; post-processor drops bad messages (no retry).
11. **Fake success** — REQUESTED/CONFIRMED while the UI still shows unscheduled. Use retriable `AuditError` when the next run should retry.
12. **Business EXCEPTION as a bare throw** — use `errorResponse` / `successResponse` + `ErrorType`.
13. **OTP/2FA without auth lock**.
14. **Self-check / assert demos left in production helpers**.
15. **Rebuilding core-owned pieces** (SQS handler, browser launch) instead of using `appt-bridge-core`.
16. **UI stage not in `this.step()`** — every UI stage in a helper (open, fill, read, search slots, go back, select, submit) must be its own `this.step(label, fn)` from `BaseAppointmentHelper` (`step` in `appt-bridge-core`). One wrap around `process()` is not enough. Do not nest `step()`. Payload `AuditError` stays outside `step` so the type stays `payloadIssue`; inside `step` a throw becomes `uiIssues`. Flag this when the diff adds or changes a UI stage that is not wrapped. Do not demand `step()` on a diff with no UI.
17. **Hashed CSS classes** — selectors with CSS-module hashes (like `body-form___1WAkm`, `Login_x__JimVZ`). They change across deploys and break.
18. **Unapproved defaults** — a default value for month, date, time, dropdown, load/shipment/temperature/truck type, contact, location, or status must be explicitly approved by the developer in the PR body or comments.
19. **Auth type misuse** — AuditError type 'authentication' only after the site shows wrong/expired/locked password. Never for timeout, server error, CAPTCHA, MFA, or page-not-loaded.
20. **Failure after submit** — after Submit/Confirm is clicked, never return a failure or retry without a verify first. A re-trigger can double-book.
21. **New test files** — test/spec files committed in a bridge PR (`.test.ts`, `.spec.ts`, `tests/`, `__tests__/`).
22. **Portal UI change without keeping old code** — a portal UI fix that deletes or rewrites the old functions instead of commenting them out and adding new ones beside them. The old path must be restorable if the portal reverts.
23. **Minimal diff violation** — changes not requested by the PR scope (unrequested refactors, style tweaks, abstraction layers).
