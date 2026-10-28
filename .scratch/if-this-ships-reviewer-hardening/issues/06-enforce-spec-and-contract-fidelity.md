# 06: Enforce spec claims and contract names

**What to build:** The reviewer must check explicit linked issues and meaningful PR-body claims against the implementation, preserve cross-repository issue coordinates, and distinguish missing, wrong, and unrequested behavior. Contract field names introduced by the change must also be used consistently across inputs, derived data, helpers, logs, and outputs. This would have challenged the delayed-overlay claim approved in [E2Open #238](https://github.com/QdRepo/appt_sys_e2open/pull/238) before [#239](https://github.com/QdRepo/appt_sys_e2open/pull/239), and the misspelled contract key approved in [Shipper Portal #6](https://github.com/QdRepo/appt_sys_e2openshipperportal/pull/6) before [#7](https://github.com/QdRepo/appt_sys_e2openshipperportal/pull/7).

**Blocked by:** 01: Replay proven missed approvals as regression cases; 03: Refuse approval when review evidence is incomplete.

**Status:** ready-for-agent

- [ ] Explicit closing references and issue URLs retain their owner, repository, and issue number and load the intended issue.
- [ ] A referenced spec that cannot be loaded or is materially truncated is reported as degraded evidence rather than silently skipped.
- [ ] Every spec finding quotes the requirement and classifies the mismatch as missing, wrong, or creep.
- [ ] Contract identifiers introduced by the diff are checked for consistent spelling and meaning across their end-to-end use.
- [ ] The E2Open regression reports the unimplemented delayed wait, and the Shipper Portal regression reports the misspelled contract key.
