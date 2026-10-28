# 02: Make automatic deep review genuinely exhaustive

**What to build:** A review automatically routed to the deep tier must behave exactly like an explicitly requested deep review: exhaustive instructions, the larger evidence and output budgets, and no finding cap. This prevents the inconsistent approvals demonstrated by the identical nine-file change in [JetroRD #10](https://github.com/QdRepo/appt_sys_jetrord/pull/10) and [JetroRD #11](https://github.com/QdRepo/appt_sys_jetrord/pull/11), where each review omitted a different mandatory finding.

**Blocked by:** 01: Replay proven missed approvals as regression cases.

**Status:** ready-for-agent

- [ ] Multi-file, complete-flow, systemic-risk, and explicitly deep reviews all use the same exhaustive review behavior.
- [ ] Automatically deep reviews have no three-finding cap and retain distinct low-severity findings after higher-severity findings.
- [ ] Review output and progress messaging accurately identify whether exhaustive deep behavior actually ran.
- [ ] The JetroRD regression reports both the swallowed availability failure and the invented required-field default in one review.
