# Observability Design — u3-team-and-data

Requirements: NFR11.32–NFR11.36 (`../nfr-requirements/observability-requirements.md`).

## Two events are worth a line, and only two

```
[export] outcome=streamed workspace=ws-… role=owner records=1482 pages=8 at=…
[export] outcome=refused workspace=ws-… role=member at=…
[workspace] outcome=deleted workspace=ws-… role=owner at=…
[workspace] outcome=absent workspace=ws-… role=owner at=…
[member] outcome=role_changed workspace=ws-… actor=owner target_role=admin at=…
```

| Field | Always | Never |
|---|---|---|
| `outcome` | ✔ | — |
| `workspace` | ✔ | — |
| `role` / `actor` | ✔ on a refusal or a delete | a user id |
| `records`, `pages` | on a completed export | any record's text, name or email |
| `at` | ✔ | — |
| the `confirm` value | — | **never** — it is the workspace's slug echoed in a URL, and a log is a permanent copy |

## What each line answers

| Question | Line |
|---|---|
| Is export being used, and how big? | `outcome=streamed` with `records` and `pages` |
| Is a member trying to export? | `outcome=refused role=member` |
| Did someone delete a workspace? | `outcome=deleted` with the actor's role |
| Was that a double-click or a bug? | `outcome=absent` — the second call, not an error |
| Did a role change happen? | `role_changed` with `target_role`, never the target's id |

## What is deliberately not logged

- **The confirmation.** It equals the slug, and a slug in a URL log is a workspace's
  public identifier written down forever.
- **The record count of a refused export.** A member learning the count from a log
  they cannot read is not a leak, but the line is not their business either.
- **Row-level anything.** The export is one line, not one per record: 50,000 log
  lines per export would bury the signal and cost more than the export.

## Health

`/health` is unchanged by this Unit. It reports the database and the public form; the
export and the delete have no configuration to report and no state to be degraded in.
A missing index would show up as a slow export, not a dead route — which is why
migration 006 is a deployment step in the infrastructure design rather than something
discovered by a health check.

## Reading an incident

| Symptom | First line to read |
|---|---|
| A person says the CSV was short | the `records` count on `outcome=streamed`, against their expectation |
| A delete "did nothing" | `outcome=absent` (already gone) versus no line at all (never reached the route) |
| A member saw the Export button | `outcome=refused role=member` proves the API refused; the button is U5's bug |
