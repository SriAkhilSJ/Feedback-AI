# Unit Story Map

**Stage:** Units Generation · **Date:** 2026-11-28
**Upstream:** `inception/user-stories/stories.md`, `unit-of-work.md`, `unit-of-work-dependency.md`

One row per story. A Unit is named only where it implements part of that story.

| Story | Unit | Directory |
|---|---|---|
| US1.1 Sign in and create a workspace | U1 | u1-walking-slice |
| US1.2 Invite team members with roles | U1; U3; U5 | u1-walking-slice; u3-team-and-data; u5-web-client |
| US1.3 Choose a folder and run the analysis | U1 | u1-walking-slice |
| US1.4 See what the run did | U1 | u1-walking-slice |
| US1.5 Judge whether the MVP is ready | U1; U2; U4; U5 | u1-walking-slice; u2-public-form; u4-reports; u5-web-client |
| US1.6 Export and delete workspace data | U3; U4; U5 | u3-team-and-data; u4-reports; u5-web-client |
| US2.1 Read both views and the metrics | U1; U5 | u1-walking-slice; u5-web-client |
| US2.2 See what to do next | U1; U5 | u1-walking-slice; u5-web-client |
| US2.3 Track what is changing | U1; U5 | u1-walking-slice; u5-web-client |
| US2.4 Download the report | U4; U5 | u4-reports; u5-web-client |
| US2.5 See honest states | U1; U5 | u1-walking-slice; u5-web-client |
| US3.1 Submit feedback without an account | U2 | u2-public-form |
| US3.2 Know what happens to my details | U2 | u2-public-form |
| US3.3 Be told when I have submitted too often | U2 | u2-public-form |
| US4.1 Verify a deploy for real | U1 | u1-walking-slice |
| US4.2 Keep tenants apart | U1; U2; U3; U4 | u1-walking-slice; u2-public-form; u3-team-and-data; u4-reports |
| US4.3 Keep failures visible | U1; U2; U3; U4 | u1-walking-slice; u2-public-form; u3-team-and-data; u4-reports |
| US4.4 Meet the accessibility and layout baseline | U5 | u5-web-client |
| US4.5 Keep the suite green at the floor | U1; U2; U3; U4; U5 | every unit's own tests |

## Cross-cutting rows

| Concern | Units | Why it spans |
|---|---|---|
| Session validation and workspace scoping | U1 provides; U2, U3, U4 call | the boundary is defined once and enforced everywhere |
| Masking before the model call | U1 | only U1 holds the provider dependency |
| Role-based visibility | U1, U3 enforce; U5 hides controls | the backend is authoritative, the client only reflects it |
| Coverage floor | every Unit | the floor is repository-wide |

## Implementation order within each Unit

- **U1:** session and workspace → folder read and dedupe → masking and provider call → themes and ranking → recommendations → trends → the slice's screens.
- **U2:** page and binding → validation → rate limit → acknowledgement-only response.
- **U3:** member list and invite → role change and removal → records export → delete with its cascade.
- **U4:** report data read → PDF sections → report CSV → authorization.
- **U5:** shell and theme → sign-in and setup → dashboard → feedback → team → public form → accessibility pass.

## Coverage verification

All 19 stories are assigned and every Unit has rows. Counts by Unit, counting a shared story once per Unit that implements part of it: U1 appears on 12 rows, U2 on 5, U3 on 4, U4 on 4, U5 on 12. US4.5 (the coverage floor) is carried by Build and Test rather than by a single Unit's row.
