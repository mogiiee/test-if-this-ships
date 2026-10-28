# 09: Approve only complete, current, clean reviews

**What to build:** A GitHub approval must mean the reviewed head is current, all required evidence was reviewed, model output is internally valid, and no findings remain. Non-blocking flow, complexity, or other real findings should produce `COMMENT`; blocker/high findings should produce `REQUEST_CHANGES`. Malformed, contradictory, or exhausted model output and degraded evidence must produce a named review failure, never approval. This changes approvals with substantive medium findings—such as [Food Authority #1](https://github.com/QdRepo/appt_sys_foodauthority/pull/1), [Costco #145](https://github.com/QdRepo/appt_sys_costco/pull/145), and [JetroRD #10/#11](https://github.com/QdRepo/appt_sys_jetrord/pull/10)—into comments.

**Blocked by:** 02: Make automatic deep review genuinely exhaustive; 03: Refuse approval when review evidence is incomplete; 04: Guarantee literal hard-rule findings; 05: Trace root cause and end-to-end flow impact; 06: Enforce spec claims and contract names; 07: Make Ponytail review first-class; 08: Review security, deployment, and test risk in normal mode.

**Status:** ready-for-agent

- [ ] Zero findings on complete evidence produce `APPROVE`, blocker/high findings produce `REQUEST_CHANGES`, and all other real findings produce `COMMENT`.
- [ ] The merge status never reports success for `COMMENT`, failed review output, degraded evidence, or a review attached to an older head.
- [ ] Review validation enforces `clean` if and only if findings are empty and rejects contradictory or partially salvaged decision data.
- [ ] The PR head is rechecked immediately before submission; a changed head is reloaded and reviewed instead of reusing the stale decision.
- [ ] The required merge status is attached to the exact reviewed commit, not whichever head happens to be current when the workflow runs.
