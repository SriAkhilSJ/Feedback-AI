# Tech Stack Decisions — u1-walking-slice

**Stage:** NFR Requirements · **Unit:** U1 · **Date:** 2026-11-29
**Sources:** `codekb/.../technology-stack.md`, `inception/practices-discovery/team-practices.md` (`## Code Style`, `## Testing Posture`)

## Decided, not reopened

| Concern | Choice | Why |
|---|---|---|
| Language and framework | Python 3.11 + FastAPI | already deployed; the walkthrough runs on it |
| Database | Supabase PostgreSQL; the query-layer filter is the tenancy fence, and the schema's row policies are not relied on | the store of record the requirements assume; the person chose the query filter over a policy fence |
| Auth | Supabase Auth issues the session; the API validates it | keeps credentials out of this codebase |
| Provider | OpenAI-compatible client, Gemini or OpenAI by one setting | FR4.2 |
| Frontend | React on Vite with Tailwind, plain `.jsx` | the team fixed the delivery stack; no TypeScript, no Next.js |
| Tests | `pytest`, `pytest-cov`, FastAPI `TestClient` | the team's affirmed tooling; installed by this Unit |
| Lint | the existing `npm run lint` (Oxlint) | formatters and linters are deferred until after v1 |

## Decisions this Unit makes

| Decision | Choice | Alternative rejected |
|---|---|---|
| Masking implementation | regex set plus a name-replacement pass, in one module | a third-party PII library: another dependency to install and validate today |
| Masking location | inside the analysis component, immediately before the call | at intake: two callers would each need to remember |
| Sentiment bands | ±0.05 | ±0.2: too blunt, see `functional-design-questions.md` |
| Theme threshold | 2 mentions | 5: would hide themes on a real first run |
| Duplicate key | content hash of the documented fields | a sequence number: not reproducible across runs |
| Run execution | in-process, one at a time, state in the database | a queue: no worker to run it on the free host |
| Paging | offset | cursor: unnecessary at this volume |
| PDF generation | on demand | cached per run: a second artefact to invalidate |

## Added by this Unit

- `pytest`, `pytest-cov`, `httpx` (for `TestClient`) — installed with the first tests.
- No new runtime dependency for masking: the standard library's regular expressions cover the rule, and a PII library would add a dependency the deadline has to validate.

## Deferred beyond v1

- Formatters and linters (team decision).
- A metrics or tracing backend (see `observability-requirements.md`).
- TypeScript on the frontend (team decision).
