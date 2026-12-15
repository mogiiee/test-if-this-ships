# How core works

Core repo: `QdRepo/appt_bridge_core` (version from the PR `package.json` tag, e.g. `#v1.0.59`). Fetched from GitHub — never from `node_modules`.

## Lifecycle (core owns this)

1. Format request → `AppointmentDetails`
2. Credentials (if auth required); check authenticationLocked — locked secrets skip every later request
3. `init` → `login` (useAuthLock is the 2FA mutex from authLock.ts)
4. `verifyAppointment` before create/change/cancel (most paths)
5. Route from verify → cancel / track / early return / change / create
6. Always `logout()` then `close()`

## VerifyResult matters

Wrong `exists`, `isRequestChanged`, or `rescheduleAllowed` changes which process runs. Call that out.

## Results

- Results must include `appointment`.
- Outbound keeps original request as `appt_req`.
- Login failure stops before verify/create.

## Browser

Prod = Hyperbrowser. Every job gets a **new isolated browser**. There is never an already-logged-in session from a previous run. When auth is required, `login` always runs. Do not review as if the portal might still be signed in.

`close()` must stop that Hyperbrowser session. Logout is still real UI sign-out (site session / seat), then close.

## `step()`

Core exports `step`. Helpers call `this.step(label, fn)` once per UI stage. On throw it screenshots and rethrows `AuditError` type `uiIssues`. Do not wrap a whole `process()` in one call, and do not nest calls.

## Catch blocks (coreLambdaHandler)

Looped-mode (payload.returnLoopedError): catch builds UNHANDLED_ERROR result, pushes to queue, sets instrumentationResult. Auth failures get the same treatment as non-looped: check AuditError type 'authentication', lock the secret if updateCredentials, replace result with AUTHENTICATION_FAILED (message, description, authenticationLocked, userId, userGroup, screenShots), push to queue. Source: core PR #105.

Non-looped: catch adds record to batchItemFailures (SQS retry), except auth failures (which lock and push AUTHENTICATION_FAILED) and TRACK_APPT (never batchItemFailures). step() rewrites throws to uiIssues.

## Group bridges

Group bridges (`quedConfigName`) use their own core tag and may have different behavior. This reviewer's core snapshot is the main core, not group core.
