# 08: Review security, deployment, and test risk in normal mode

**What to build:** Every ordinary review should assess authentication and authorization changes, secret or sensitive-data exposure, unsafe execution and URLs, deployment/install behavior, dependency resolution, and whether changed behavior has focused regression coverage. The reviewer may suppress a duplicate CI diagnostic only after observing the actual check result, not because CI might catch it. [Food Authority #1](https://github.com/QdRepo/appt_sys_foodauthority/pull/1) and [#2](https://github.com/QdRepo/appt_sys_foodauthority/pull/2) are the proven deployment regression; no defensible security exploit was found in the sampled PRs, so security fixtures in this ticket are preventative and must be labeled as such.

**Blocked by:** 01: Replay proven missed approvals as regression cases; 03: Refuse approval when review evidence is incomplete.

**Status:** ready-for-agent

- [ ] Normal and deep reviews both run the security, deployment, dependency, and test-adequacy checks.
- [ ] Review input includes observed check-run conclusions and diagnostics when CI-based suppression is considered.
- [ ] A finding is suppressed as a CI duplicate only when the same concrete defect already appears in an observed failing check.
- [ ] Focused preventative fixtures cover credential logging, unsafe dynamic execution/URLs, and authentication gaps without presenting them as historical production misses.
- [ ] The Food Authority regression reports the broken install/deploy path and the missing deployment validation.
