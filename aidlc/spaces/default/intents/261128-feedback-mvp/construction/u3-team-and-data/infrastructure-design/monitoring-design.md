# Monitoring Design — u3-team-and-data

**Upstream:** `construction/u3-team-and-data/nfr-design/observability-design.md`, `infrastructure-design/infrastructure-specification.md`, `inception/requirements-analysis/requirements.md` (NFR9)

No new monitoring infrastructure. Two log lines and a deploy check, both defined in
the NFR design.

## The signals, and where they come from

| Signal | Source | Worth acting on |
|---|---|---|
| Export volume | `[export] outcome=streamed records=N pages=M` | a workspace whose exports keep growing past ~40,000 records: the 50,000 ceiling is next |
| Export refusal | `[export] outcome=refused role=member` | one is a UI bug in U5; many is a role misconfiguration |
| Deletion | `[workspace] outcome=deleted role=owner` | any deletion is worth knowing about; there is no undo |
| A double-click | `[workspace] outcome=absent` | a person clicking twice, not an error |
| A slow delete | the gap between the request line and the response line | with migration 006 it is seconds; without it, minutes — this is how the missing index shows up |

## `/health`

Unchanged. This Unit has no setting to be degraded in, and adding a field would tell
a stranger that the delete route exists. The one deployment fact it needs — that
migration 006 is applied — is not observable from health without a query this Unit
does not want to pay for on every probe.

## Log lines

```
[export] outcome=streamed workspace=ws-… role=owner records=1482 pages=8 at=…
[export] outcome=refused workspace=ws-… role=member at=…
[workspace] outcome=deleted workspace=ws-… role=owner at=…
[workspace] outcome=absent workspace=ws-… role=owner at=…
```

Never: the confirmation slug, a record's text, a customer name, an email, a user id.

## What a deploy check should assert

1. `/health` is `healthy` (U2's rule still holds).
2. **Export with no completed run**: a workspace with records and no completed run
   returns `200`, a header row, and two empty columns — not a `409`, not a crash.
3. **The role refusal**: a member's export answers `403`, and the body names the role.
4. **The confirmation**: an owner's delete with the wrong `?confirm=` answers `400`
   with `field: confirm`, and the workspace still exists.
5. **The delete on real volume**: a workspace with a few thousand records deletes in
   seconds. This is the only assertion that proves migration 006 is applied; without
   it the check passes slowly, which is why it gets a ceiling rather than a note.

## Alerts

None, for the same reason as U2: one operator, no alerting channel. The first alert to
add, if the product is used in anger, is "an export ran longer than 5 minutes" — it
means either the ceiling is wrong or an index is missing, and both are worth knowing
before a customer says the file never arrived.

## Sources

- NFR9 from `inception/requirements-analysis/requirements.md`.
- The outcome vocabulary from `nfr-design/observability-design.md`.
- Migration 006's nine indexes from `infrastructure-design/infrastructure-specification.md`.
