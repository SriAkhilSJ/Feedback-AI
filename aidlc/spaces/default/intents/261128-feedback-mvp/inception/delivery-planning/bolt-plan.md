# Bolt Plan

**Stage:** Delivery Planning · **Date:** 2026-11-28
**Upstream:** `inception/requirements-analysis/requirements.md`, `inception/user-stories/stories.md`, `inception/domain-design/components.md`, `inception/units-generation/unit-of-work.md`, `inception/units-generation/unit-of-work-dependency.md`, `inception/units-generation/unit-of-work-story-map.md`, `inception/contract-design/contract-summary.md`, `inception/practices-discovery/team-practices.md`

A **Bolt** is one build pass over a piece of the work, ending in something that runs. This plan gives five Bolts, one per Unit of Work, built one at a time.

## Bolt 1 — Walking slice (U1 `u1-walking-slice`) · **walking skeleton**

- **Units:** U1 only.
- **Walking skeleton:** yes. This is the first Bolt and the thin end-to-end slice the team affirmed.
- **What it proves end to end:** the whole path runs on real data — sign in, create a workspace, choose a folder, press Run analysis, see the top-good and top-bad views with categories and mention counts, see recommendations and trends.
- **Definition of Done:** the walkthrough steps above complete with no visible error on a real CSV folder; masking is applied before every model call; a re-run does not double-count; the 401 and 403 paths behave; the coverage floor passes for the code this Bolt adds.
- **Confidence hypothesis:** if the slice runs end to end, then the repository's four trust boundaries — session, tenant scope, masked model call, and a real store of record — actually connect, which no design document has yet shown.
- **Expected demo:** the person runs the walkthrough on their own machine and reaches a populated dashboard.
- **Prerequisites:** the model API key, one real CSV folder, and a reachable Postgres.

## Bolt 2 — Public feedback form (U2 `u2-public-form`)

- **Units:** U2.
- **Definition of Done:** a visitor submits from a workspace-scoped public page with no sign-in; optional name and email are stored and excluded from model text; the sixth submission from one source in an hour is refused with HTTP 429 and a retry time; the response carries only an acknowledgement.
- **Confidence hypothesis:** if the unauthenticated path is genuinely bounded — one write, no read, rate limited — then the only hole in tenant isolation is closed and can be demonstrated rather than asserted.
- **Expected demo:** a submission made from a phone appears in the Feedback list and joins the next run.
- **Prerequisites:** Bolt 1.

## Bolt 3 — Team and workspace data (U3 `u3-team-and-data`)

- **Units:** U3.
- **Definition of Done:** an owner invites an admin and a member; roles change; removal works; an admin can export and cannot delete; a member sees neither control and is refused at the endpoint; deleting a workspace removes every dependent row in one transaction.
- **Confidence hypothesis:** if role rules hold at the endpoint and not only in the UI, then the product can be handed to a real business without every member seeing everything.
- **Expected demo:** the owner invites someone, that person signs in with the member role, and the admin/member differences are visible in the same workspace.
- **Prerequisites:** Bolt 1.

## Bolt 4 — Reports (U4 `u4-reports`)

- **Units:** U4.
- **Definition of Done:** the PDF carries the six sections in order and labels every satisfaction figure sentiment-derived; the report CSV carries the report's own rows; the per-record export carries its eight columns; a member is refused on both; with no completed run the download reports that rather than emitting an empty file.
- **Confidence hypothesis:** if both documents download from one component with one permission check, then the two-CSV confusion the design review caught cannot reappear in the build.
- **Expected demo:** a PDF and a CSV downloaded from the dashboard, both readable, the metrics labelled as proxies.
- **Prerequisites:** Bolt 1.

## Bolt 5 — Web client (U5 `u5-web-client`)

- **Units:** U5.
- **Definition of Done:** every screen exists with its five states; the shell carries the workspace name, three nav items and the theme toggle; role-based visibility matches the backend; the accessibility checklist's automated and keyboard passes both pass; layouts hold from 320px to 1440px.
- **Confidence hypothesis:** if the screens hold at the smallest and largest widths and by keyboard alone, then the product is demonstrable to a real business rather than only to its builder.
- **Expected demo:** the full walkthrough performed in the finished shell, in both themes, with a keyboard.
- **Prerequisites:** Bolts 1–4, because every screen calls at least one of them.

## Sequence

Bolt 1 → Bolt 2 → Bolt 3 → Bolt 4 → Bolt 5, one at a time. The order follows the dependency DAG exactly; Bolts 2, 3 and 4 could run concurrently but the person chose serial execution, which also keeps one working copy and one story at a time.
