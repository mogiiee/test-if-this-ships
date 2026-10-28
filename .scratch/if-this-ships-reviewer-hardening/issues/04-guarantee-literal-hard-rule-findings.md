# 04: Guarantee literal hard-rule findings

**What to build:** Mechanically detectable always-flag violations introduced by a PR must survive even when the model overlooks them. Add a deterministic safety net for patterns such as bridge-helper `try/catch`, `originalRequest`, `throw new Error`, invented defaults, logout stubs, and other literal hard rules, then merge and deduplicate those findings with the model review. [JetroRD #10](https://github.com/QdRepo/appt_sys_jetrord/pull/10) and [JetroRD #11](https://github.com/QdRepo/appt_sys_jetrord/pull/11) prove that prompt-only enforcement currently drops mandatory findings.

**Blocked by:** 01: Replay proven missed approvals as regression cases; 03: Refuse approval when review evidence is incomplete.

**Status:** ready-for-agent

- [ ] Each mechanically detectable always-flag rule has a focused positive and negative regression case.
- [ ] Checks apply to introduced behavior in the relevant code scope and do not report unchanged legacy lines or unrelated text.
- [ ] Deterministic and model findings for the same concern collapse into one correctly located finding.
- [ ] A deterministic hard-rule finding forces `clean=false` and cannot be deleted by contradictory model output.
- [ ] The JetroRD regression reports both mandatory concerns in a single run regardless of model response.
