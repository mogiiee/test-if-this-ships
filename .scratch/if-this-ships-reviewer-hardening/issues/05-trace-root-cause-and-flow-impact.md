# 05: Trace root cause and end-to-end flow impact

**What to build:** Reviews should follow a changed behavior through its callers, sibling reads, and appointment lifecycle instead of judging only the edited lines. The result must tell developers which flow changed and whether the change adds waits, retries, user actions, operational steps, or route changes—even when the impact is non-blocking. This should expose the wrong search and row-selection behavior approved in [Costco #144](https://github.com/QdRepo/appt_sys_costco/pull/144) before [#145](https://github.com/QdRepo/appt_sys_costco/pull/145), the hidden no-menu wait approved in [E2Open #235](https://github.com/QdRepo/appt_sys_e2open/pull/235) before [#241](https://github.com/QdRepo/appt_sys_e2open/pull/241), and the sibling response keys missed by [Voice Scheduling #98](https://github.com/QdRepo/appt_sys_voicescheduling/pull/98) before [#99](https://github.com/QdRepo/appt_sys_voicescheduling/pull/99).

**Blocked by:** 01: Replay proven missed approvals as regression cases; 03: Refuse approval when review evidence is incomplete.

**Status:** ready-for-agent

- [ ] The reviewer identifies the affected appointment flow and gives a concise before/after behavior description.
- [ ] Changed symbols are checked against relevant callers, sibling accesses, and lifecycle routing before the review is finalized.
- [ ] Added waits, retries, UI/process steps, and response-routing changes appear as explicit impact notes with their consequence.
- [ ] A narrow symptom patch is called out when the same contract or failure mode remains in sibling code.
- [ ] The Costco, E2Open, and Voice Scheduling regressions each produce the expected end-to-end concern.
