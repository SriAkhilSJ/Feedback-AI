# Security Requirements — u5-web-client

**Upstream:** `../functional-design/functional-spec.md` (S1, S5, S6, S7, the role rules),
`../functional-design/rules.md` (BR12.5–BR12.10), `inception/requirements-analysis/requirements.md`
(NFR1, NFR2, NFR4), `inception/contract-design/contract-summary.md` (C1–C4, C9),
`aidlc/spaces/default/memory/team.md` (Deployment > Configuration).

The SPA is the only part of this product that runs on a stranger's machine. Its job is not to
enforce anything — the API does that — but to never leak, never lie about what it can do, and
never render a customer's text as code.

| ID | Requirement | Target | Threat | Verified by |
|---|---|---|---|---|
| NFR13.7 | The token lives in one place, and that place is the auth client's | **Today three files write it to a bespoke `localStorage` key** (`frontend/src/context`'s session helpers). This Unit removes those writes and reads the session from the Supabase client alone; no token reaches a URL, a log or `window`, and a test asserts the bespoke key is written nowhere | A token in a URL leaks through Referer, history and screenshots; a token in a log outlives the session; two places to store it is two places to forget to clear | A test that `localStorage.setItem` is called by no module except the Supabase client's own, and a manual check of the network panel in the walkthrough |
| NFR13.8 | No secret is in the bundle | Only `VITE_` variables that are publishable exist in `frontend/.env`; the service-role key and the model key never do | A bundled secret is a public secret | A CI assertion that the built JS contains no `service_role`, no `sb_secret`, and no key matching the LLM provider's prefix |
| NFR13.9 | Customer text is rendered as text | Every customer-derived string renders through React's own escaping — never `dangerouslySetInnerHTML` anywhere in the codebase | A feedback message containing `<img onerror=…>` executing in the owner's browser | A source assertion that `dangerouslySetInnerHTML` appears zero times, plus a test rendering a record whose text is a script tag and asserting the tag appears as characters |
| NFR13.10 | A hidden control is not the enforcement, and the design says so | Every role-gated control is *also* refused by the API; the UI's hiding is described as courtesy, never as the rule | A person who unhides a button with devtools should get a `403`, not an export | The existing API tests (U3's role matrix) plus a UI test that a member's Team screen shows no invite and no delete |
| NFR13.11 | The public form is usable with no session and carries none | `/f/:slug` mounts no shell, reads no token, and sends no `X-Workspace-Id` | A leaked authenticated context on an unauthenticated page | A test that the public route renders with an empty session store and that its fetch carries no Authorization header |
| NFR13.12 | A download cannot execute, and the filename is the server's | The PDF and CSV are fetched as blobs and saved with the `Content-Disposition` filename the API returned; the filename is never composed in the client | A client-side filename built from a workspace name is a header-injection and a path problem in one | A test that the download helper reads the header and falls back to a fixed name, never to user text |
| NFR13.13 | No personal data in a URL, a log or a rendered error | No route path or query carries an email, a name or a record's text; the console carries no payloads; an error renders the API's sentence and never a stack | URLs land in analytics, history and shared screenshots; a stack trace is a map of the system | A test that the error boundary renders `message` and not `stack`, and a source check that `console.log` of a response body appears nowhere |
| NFR13.14 | The dependency surface is the one already chosen | No new runtime dependency for routing, state, HTTP or charts without an entry in the tech-stack decisions | Every dependency is a supply-chain path and a review burden | `frontend/package.json` reviewed at Build and Test against TS-U5 decisions |
| NFR13.15 | The build serves nothing but the SPA | Vercel serves the built assets with an SPA rewrite; no directory listing, no source map in production | A production source map hands over the whole client | A build assertion that `sourcemap` is false, and the `vercel.json` rewrite reviewed |

## What the SPA deliberately does not claim

- **It does not enforce roles.** The API does (U3's `assert_role`). The UI hides controls so a
  member is not offered an action that will fail; unhide them and the API still refuses.
- **It does not sanitise the customer's text itself.** React escapes by default, and the one way
  to defeat that (`dangerouslySetInnerHTML`) is banned outright rather than wrapped.
- **It does not store anything.** No cache, no IndexedDB, no service worker: a refresh is the
  source of truth.

## Accepted risks

| Risk | Residual control |
|---|---|
| A person with devtools can see every request the SPA makes | That is the browser; the token is theirs and the API scopes every call to their workspace |
| The session lives in the browser's storage, as Supabase requires | `no-store` on API responses, a logout that clears it, and no token in a URL |
| A slow cold start looks like a broken page | The 2 s cold-start sentence (NFR13.3) and a 60 s ceiling |

## Canonical IDs

| Canonical | Alias |
|---|---|
| NFR13.7 | NFR-S1 |
| NFR13.8 | NFR-S2 |
| NFR13.9 | NFR-S3 |
| NFR13.10 | NFR-S4 |
| NFR13.11 | NFR-S5 |
| NFR13.12 | NFR-S6 |
| NFR13.13 | NFR-S7 |
| NFR13.14 | NFR-S8 |
| NFR13.15 | NFR-S9 |

## Sources

- NFR1, NFR2 and NFR4 from `inception/requirements-analysis/requirements.md`.
- U3's role matrix and the report route's headers, as built.
- `frontend/.env` and `frontend/vercel.json` as they exist in this repository.
