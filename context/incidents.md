# Incidents

Real production incidents that must be caught. Each pattern is blocker/high severity unless stated otherwise.

## auth-lock-both-modes (blocker)

An auth failure must lock and return AUTHENTICATION_FAILED in looped mode (payload.returnLoopedError) and normal mode. Source: FourKites Amazon Dec 7, 24 logins; core PR #105; Kishore: "This is not Amazon specific - it is for all bridges".

## auth-type-only-for-bad-password (blocker)

AuditError type 'authentication' only after the site shows wrong, expired or locked password. Never for timeouts, server errors, CAPTCHA, MFA, page not loaded. Source: NTGO Refresco #28658, STVV SAPSmithfield #28181 were locked after a server error.

## no-login-retry-loop (blocker)

No retry loop around login/OTP/MFA. Source: CFAA RyderShare Target #28554 locked the customer's own portal account.

## auth-throw-outside-step (high)

step() rewrites any throw to uiIssues, so auth errors must be thrown outside step(). A returned login failure never locks.

## core-blast-radius (blocker, core)

Any core change that widens what locks, retries or nulls affects every bridge. Source: rejected core one-liner that locked on CAPTCHA/MFA too.

## falsy-zero (high; blocker in core)

"x || null", "|| 0", "|| ''" on numbers/booleans. Source: core requestFormatter temperature min/max turns 0F to null; Arrivy then throws "temperature required".

## no-silent-retry-loop (high)

A known "page changed" state must return a clear failure, not throw into SQS redelivery. Source: Arrivy #26642 340 runs over 4 days, BGLF Arrivy #26514 300+ silent retries; Cheney #28 disabled calendar arrow, 354 retries. maxApproximateReceiveCount is only logged in core.

## hashed-css-class (high)

Selectors with CSS-module hashes (like body-form___1WAkm, Login_x__JimVZ). Source: Arrivy, FourKites wrong-password check.

## isvisible-timeout (high)

isVisible({timeout}) ignores the timeout. Source: NFI #28246 (PR #28).

## read-right-after-submit (high)

Reading an error/result right after a click with no wait for the next proof element. Source: FourKites wrong-password check.

## label-match-exact-or-substring (high)

Exact equality broke on "Delivery" vs "Delivery Only" (Arrivy #26514); substring picked LTL for TL (Capstone #40/#42). Match a whole token, and say what happens on no match.

## mapping-complete (high)

Every known input value needs a branch (V, R, VR, and 2.0 labels Freezer/Cooler/Dry); the default must be approved or REQ_OPT_NOT_FOUND. Source: Arrivy PR #9.

## old-format-requests (high)

details.payload only exists on 2.0 requests; reading it on old-format requests crashes, and required fields can arrive empty. Source: Arrivy PR #9 (truckType, Booking Agent).

## shared-helper-callers (high)

A changed shared helper must be checked against every caller. Source: Arrivy commit 7309602 findInputByLabel loose label match, may resolve several labels to one input.

## no-failure-after-submit (blocker)

After Submit/Confirm is clicked, never return a failure or retry without a verify first, or a re-trigger can double-book. Source: Arrivy 7309602 Confirm Booking; Conduit PR #11.

## confirmation-and-status (blocker)

A read confirmation code must go in `confirmation` (becomes appt_conf_code); status must come from the page, not a constant. Source: Conduit #27632 put OUYMSH in shipper_conf_code, left conf_code "", always REQUESTED on "confirmed".

## req-opt-shape (blocker)

REQ_OPT_NOT_FOUND invalid_field is the payload key read; metadata keyed by that field with req_option and non-empty available_options. Wrong shape is dropped, not retried. Source: Arrivy PR #9.

## partial-booking (high)

Some POs booked means PARTIALLY_CONFIRMED with every PO once in ref_nums_status; no Number() on POs. Source: Cheney #28.

## required-only-if-shown (medium)

Check the site shows a field before calling it required. Source: Lidl #22.

## read-back-typed-values (medium)

Read back and check typed date/time values. Source: YMS #6 minute not saved.

## optional-controls (medium)

A control missing on some forms must be skipped, and timeouts must name the step, wait and missing control. Source: FourKites #74.

## element-type-and-date (medium)

Don't assume input vs select; only book slots read from the requested date. Source: Bozzutos #6/#7.

## track-covers-all-states (high)

Track must return a result for every reachable state. Source: Capstone #39/#41 (76 false ORDER_NOT_FOUND every 15 min).

## quantity-fallbacks (high)

No invented quantities or fields filled from the wrong source. Source: Capstone pallet default 30; Ryder Dollar Tree palletCount = piece count.

## approved-mapping-not-used (medium)

When an approved mapping exists (Conduit Load Type from equipmentType, Amogh Oct 7), flag choices from direction words only. Source: Conduit Pittston.

## deploy-hides-failure (high)

Workflow steps that can hide a failed command (retry wrapper ending in echo, "|| true", no set -e). Source: Arrivy #8.

## test-files-committed (high)

New test/spec files in a bridge PR. Source: Amogh's rule; Capstone #42.

## transplace-kohls-ui-change (blocker)

The site changed so PO picking, select-all and Release POs broke. Flag any change that clicks "Release POs" (automation must never click it), and flag a portal UI fix that deletes or rewrites the old functions instead of commenting them out and adding new ones beside them (the old path must be restorable if the portal reverts). Login and logout changes for a UI change must be reviewed too.

## frzf-cancel-flows (blocker)

A new cancel flow is a new flow per site. Flag a cancel flow that reuses booking selectors or steps without proving they exist on the cancel page, or that reports success without reading the site's cancel confirmation. Source: FRZF #27608 cancel flows (Americold, Cheney Brothers).
