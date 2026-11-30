# Unit Dependencies

**Stage:** Units Generation · **Date:** 2026-11-28
**Upstream:** `inception/domain-design/components.md`, `inception/domain-design/decisions.md`, `unit-of-work.md`

This is topology only. Which Unit ships first is Delivery Planning's decision; this document states what may depend on what.

```yaml
units:
  - name: u1-walking-slice
    kind: service
    depends_on: []
  - name: u2-public-form
    kind: service
    depends_on: [u1-walking-slice]
  - name: u3-team-and-data
    kind: service
    depends_on: [u1-walking-slice]
  - name: u4-reports
    kind: service
    depends_on: [u1-walking-slice]
  - name: u5-web-client
    kind: ui
    depends_on: [u1-walking-slice, u2-public-form, u3-team-and-data, u4-reports]
```

## Dependency graph

```mermaid
flowchart BT
    U1["U1 u1-walking-slice"] 
    U2["U2 u2-public-form"] --> U1
    U3["U3 u3-team-and-data"] --> U1
    U4["U4 u4-reports"] --> U1
    U5["U5 u5-web-client"] --> U1
    U5 --> U2
    U5 --> U3
    U5 --> U4
```

Text fallback: every other Unit depends on U1. U2, U3 and U4 have no edges between them. U5 depends on all four backend Units. There are no cycles.

## Integration points

| From | To | What crosses | Mechanism |
|---|---|---|---|
| U2 → U1 | Units | submissions appended to FeedbackIntake's records, analysed by a run | same process, shared component boundary |
| U3 → U1 | Units | membership rows and the `WorkspaceDeleted` event each component consumes | same process, domain event |
| U4 → U1 | Units | themes, recommendations, trends and run identity read for documents | same process, shared read model |
| U5 → U1–U4 | Units | every HTTP call the screens make; the session token travels with each | REST over JSON |

## The walking slice

U1 is the first Unit in the resolved order and is the integrated slice: it runs the whole path — sign in, workspace, folder, run, both views, recommendations, trends — on real data, before U2, U3 or U4 begin. That is why U1 carries the components the other Units read from rather than a layer of them.

## Parallel development opportunities

Once U1 lands, U2, U3 and U4 have no dependency on each other, so they may be built concurrently, each in its own copy of the project alongside U1. U5 depends on all four because every authenticated screen calls at least one of them: sign-in and the dashboard call U1, the public page is U2's, team and export call U3, and downloads call U4.

## Constraints carried into every Unit

- Session validation and workspace scoping are U1's to provide and every Unit's to call; none re-implements them.
- Only U1 may reach the model provider, and only after masking.
- The 80% whole-repository coverage floor applies per Unit's own tests.
