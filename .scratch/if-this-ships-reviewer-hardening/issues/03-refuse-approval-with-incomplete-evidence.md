# 03: Refuse approval when review evidence is incomplete

**What to build:** The reviewer must know whether it received enough evidence to judge the whole change. It should review every changed source file, recover full content when GitHub omits or truncates a patch, compare relevant base/head dependency manifests and resolved lock entries, and surface failed core/spec/file fetches. If material evidence is still unavailable, it must explain the gap instead of approving. This must catch the install/deploy mismatch approved in [Food Authority #1](https://github.com/QdRepo/appt_sys_foodauthority/pull/1) and repaired after production failure in [Food Authority #2](https://github.com/QdRepo/appt_sys_foodauthority/pull/2).

**Blocked by:** 01: Replay proven missed approvals as regression cases.

**Status:** ready-for-agent

- [ ] Every changed file is represented by a complete reviewable patch or full base/head content, including files for which GitHub omits `patch`.
- [ ] Review routing counts all changed files even when lockfile content is summarized separately.
- [ ] Dependency changes include the relevant base/head manifest and resolved lock information needed to judge installation and deployment.
- [ ] Missing, failed, or truncated material evidence produces a named degraded-evidence result and can never produce `APPROVE`.
- [ ] The Food Authority regression explains that the committed token placeholder was not replaced by the existing deployment workflow.
