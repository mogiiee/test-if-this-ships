# 10: Secure reviewer commands and learned policy

**What to build:** Only authorized maintainers should be able to waive a review or change reviewer policy. Repository-scoped teaching should be the default, global lessons should require explicit privileged approval, and learned notes must not override security or review-integrity invariants. Public review entry points must authenticate callers and restrict target repositories, production webhooks must require valid signatures, and a human approval must not be converted automatically into a clean bot approval. The current behavior is visible in [override scenario #8](https://github.com/mogiiee/test-if-this-ships/pull/8), where an override minted bot approvals over a logout blocker, and [teach scenario #9](https://github.com/mogiiee/test-if-this-ships/pull/9), where a PR comment installed an all-bridges policy.

**Blocked by:** 01: Replay proven missed approvals as regression cases.

**Status:** ready-for-agent

- [ ] Override, teach, and global-scope actions reject unauthorized actors using repository permission or an explicit trusted-maintainer policy.
- [ ] A normal teach command applies only to the current repository; global scope requires an explicit privileged action and remains auditable.
- [ ] Security, authentication, evidence-completeness, output-integrity, and merge-SHA rules cannot be disabled by learned text.
- [ ] Production startup fails when webhook verification is not configured, and invalid or missing signatures are rejected.
- [ ] Manual review requests require authentication, enforce an allowed repository scope, and have abuse protection.
- [ ] Human approval and authorized waiver remain distinguishable from a clean if-this-ships approval in review history and merge policy.
