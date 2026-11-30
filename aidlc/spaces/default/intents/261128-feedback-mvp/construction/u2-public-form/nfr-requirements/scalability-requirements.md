# Scalability Requirements — u2-public-form

**Upstream:** `functional-design/functional-spec.md` (Data, NFR posture), `functional-design/rules.md` (BR9.4, BR9.8, BR9.10, BR9.12), `inception/requirements-analysis/requirements.md` (NFR2), `codekb/AI-Feedback-Intelligence-System/technology-stack.md`

v1 runs one Uvicorn worker on a 512 MB free instance, so "scalable" here means
"cost bounded per request", not "handles a crowd".

| ID | Requirement | Target | Bounds |
|---|---|---|---|
| NFR-SC1 | The event table is swept globally, on **every** request including a refused one | Inside the same transaction as the request's own write: `DELETE … WHERE accepted_at < now() - interval '1 hour'`, index-backed on `accepted_at`, with no workspace predicate | The sweep must run on the probe and refusal paths too, because the door ships closed and a closed door's probe rows would otherwise never expire (review-02 R-14). With that, the table holds at most the last hour of traffic plus whatever is written between two requests |
| NFR-SC2 | No unbounded per-request work | Every query names an index and is restricted to the window, and the body is capped at 32 KB before parsing | An anonymous caller must not be able to force unbounded read or parse work |
| NFR-SC3 | No server-side cap on public records in v1 | Stated, not hidden: the ceiling on records is `5 × distinct caller networks × hours`. One accepted record is one paid model call in the next run | The owner's controls are the door's closed default and the ability to close it. A per-workspace quota is deferred to v2 with a named decision, not silently absent |
| NFR-SC4 | The route adds no scheduled job | Expiry rides the admission transaction — now globally — so nothing wakes the free instance to clean | A cron that only runs while someone is submitting is the same cron |
| NFR-SC5 | Concurrency is bounded by the lock, not by the row count | One advisory lock per (workspace, caller key); held for one transaction | Two different callers never contend |

## What "growth" means here, precisely

| Object | Grows with | Removed by |
|---|---|---|
| `public_submission_events` (accepted) | Accepted submissions in the last hour, across all workspaces | The next admission anywhere (global sweep) |
| `public_submission_events` (probe) | Probes in the last hour, across all callers | The same sweep |
| `feedback_records` (public) | Every accepted submission ever | Nothing — no delete path exists; a workspace delete cascades |
| Model spend | One call per stored public record, in the next run | The rate limit and the door |

The third row is the one a person should read twice. It is the honest cost of an
anonymous write on a paid provider, and it is why the door ships closed.

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR10.22 | NFR-SC1 |
| NFR10.23 | NFR-SC2 |
| NFR10.24 | NFR-SC3 |
| NFR10.25 | NFR-SC4 |
| NFR10.26 | NFR-SC5 |

## Sources

- FR3.4 and FR3.5 from `inception/requirements-analysis/requirements.md`.
- BR9.4/BR9.8/BR9.10/BR9.12 from `functional-design/rules.md`.
- The 512 MB / one-worker topology from `aidlc/spaces/default/memory/team.md`.
