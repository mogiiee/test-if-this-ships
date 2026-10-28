# 11: Pin a supported runtime and run checks before merge

**What to build:** Deploy the reviewer from a reproducible, supported dependency set and verify its production authentication path before changes merge. The declared AWS SDK must include the web-identity operation the service calls, the Anthropic workload-identity integration must match the supported SDK surface, and operator documentation must describe the actual WIF/OIDC deployment and current bot behavior rather than stale API-key/static-key instructions. The published [AWS WIF change](https://github.com/mogiiee/test-if-this-ships/commit/addb497047ad20ae1081bfe2a5bced29d225c1a4) added that runtime call without a dependency lock or a sufficiently new declared boto3 minimum.

**Blocked by:** 01: Replay proven missed approvals as regression cases.

**Status:** ready-for-agent

- [ ] Runtime and transitive dependencies are locked, and local, CI, and container builds install that same resolved set.
- [ ] The declared boto3 minimum includes `get_web_identity_token`; a smoke check constructs the production WIF client and verifies the operation exists without requiring a live token exchange.
- [ ] Pull requests run the complete selfcheck, stress suite, dependency-install check, and ticket-01 regression suite before merge.
- [ ] Dependency update failures are visible before deployment and do not first surface during an App Runner rollout.
- [ ] Documentation matches the deployed bot name, AWS OIDC/WIF setup, current registry/service configuration, hot-loaded review context, and actual model-routing behavior.
