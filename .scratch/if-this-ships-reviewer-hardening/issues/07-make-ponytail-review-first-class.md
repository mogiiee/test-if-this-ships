# 07: Make Ponytail review first-class

**What to build:** Ordinary reviews should retain concrete simplicity findings when the same result can use less code, fewer files, an existing core/platform feature, or one shared fix. Review unnecessary abstractions, forwarding wrappers, duplicated logic, dependency additions, unrelated churn, and symptom-only patches, but report them only when a specific simpler alternative and consequence can be named. Use [C3 Dollar Tree #50](https://github.com/QdRepo/appt_sys_c3dollartree/pull/50), whose approved Docker prune/copy strategy was removed in [#51](https://github.com/QdRepo/appt_sys_c3dollartree/pull/51), as a change-minimization regression rather than proof of an undisclosed failure; [Voice Scheduling #98/#99](https://github.com/QdRepo/appt_sys_voicescheduling/pull/98) supplies the root-cause-versus-local-patch case.

**Blocked by:** 01: Replay proven missed approvals as regression cases; 03: Refuse approval when review evidence is incomplete; 05: Trace root cause and end-to-end flow impact.

**Status:** ready-for-agent

- [ ] A simplicity finding names the unnecessary construct, the existing simpler option, and the maintenance or flow consequence.
- [ ] Reviews check standard library, platform/core behavior, installed dependencies, and existing repository patterns before proposing new code.
- [ ] Unrequested abstractions, duplicated diff logic, and one-off symptom patches remain visible instead of being dropped first by the finding cap.
- [ ] Reasonable complexity with no concrete simpler alternative does not generate a style-only finding.
- [ ] The C3 Dollar Tree and Voice Scheduling regressions produce actionable simplicity/root-cause notes.
