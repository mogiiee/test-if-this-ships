# 01: Replay proven missed approvals as regression cases

**What to build:** Give maintainers one reproducible review check built from real PRs that if-this-ships approved before a follow-up exposed a missed problem. The corpus must preserve the decision-relevant PR metadata, review input, bot verdict, expected finding, and follow-up evidence from E2Open [#238](https://github.com/QdRepo/appt_sys_e2open/pull/238)/[#239](https://github.com/QdRepo/appt_sys_e2open/pull/239) and [#235](https://github.com/QdRepo/appt_sys_e2open/pull/235)/[#241](https://github.com/QdRepo/appt_sys_e2open/pull/241), Food Authority [#1](https://github.com/QdRepo/appt_sys_foodauthority/pull/1)/[#2](https://github.com/QdRepo/appt_sys_foodauthority/pull/2), JetroRD [#10](https://github.com/QdRepo/appt_sys_jetrord/pull/10)/[#11](https://github.com/QdRepo/appt_sys_jetrord/pull/11), Shipper Portal [#6](https://github.com/QdRepo/appt_sys_e2openshipperportal/pull/6)/[#7](https://github.com/QdRepo/appt_sys_e2openshipperportal/pull/7), Costco [#144](https://github.com/QdRepo/appt_sys_costco/pull/144)/[#145](https://github.com/QdRepo/appt_sys_costco/pull/145), Voice Scheduling [#98](https://github.com/QdRepo/appt_sys_voicescheduling/pull/98)/[#99](https://github.com/QdRepo/appt_sys_voicescheduling/pull/99), and C3 Dollar Tree [#50](https://github.com/QdRepo/appt_sys_c3dollartree/pull/50)/[#51](https://github.com/QdRepo/appt_sys_c3dollartree/pull/51).

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] One command runs the historical regression corpus and exits non-zero when an expected review concern is absent.
- [ ] Every case identifies the original approval, the concrete missed concern, its expected axis/severity, and the follow-up PR that proves or clarifies the miss.
- [ ] Deterministic pipeline checks run without GitHub or model credentials; an opt-in live-model run reports model-level recall separately.
- [ ] Fixtures contain only the decision-relevant material needed to reproduce each review and do not depend on mutable live PR state.
