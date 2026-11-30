# Security Design — u5-web-client

**Upstream:** `../nfr-requirements/security-requirements.md` (NFR13.7–13.15),
`../functional-design/functional-spec.md`, `../functional-design/rules.md` (BR12.5–BR12.10),
`inception/contract-design/contract-summary.md` (C1–C4, C9).

## The token, named

The requirement said "nowhere else"; the code says otherwise. Three files write the session to
a bespoke `localStorage` key today:

| File | Line | What it writes | What replaces it |
|---|---|---|---|
| `frontend/src/pages/SignIn.jsx` | 54 | `localStorage.setItem('supabase_auth_token', token)` | the Supabase client's own session |
| `frontend/src/context/AuthContext.jsx` | 19, 28 | the same key on sign-in and on refresh | `supabase.auth.getSession()` |
| `frontend/src/context/AuthContext.jsx` | 99–100 | removes the key and `demo_user` on sign-out | the client's `signOut()` |
| `frontend/src/services/api.js` | 19, 23 | **reads** it for the bearer, and `active_workspace_id` for the tenant header | the client's session accessor |

The key is `supabase_auth_token`, not a bespoke `fb_token`. `AuthContext.jsx` also writes a
`demo_user` (lines 38, 49, 67, 90) — the demo fallback this intent is removing, and the reason
NFR13.22's "nothing invented" assertion exists. Both keys go: the session comes from the Supabase
client, and a workspace with no data renders its empty state rather than a demo account.

This Unit removes all three writes. What remains is Supabase's own storage, which the platform
requires and which the logout path clears — stated plainly rather than claimed as "nothing in
`localStorage`". The test asserts `fb_token` is written by **no** module.

## What the client may and may not do

| Control | Client | API | How it is verified |
|---|---|---|---|
| Hide export and delete from a member | yes, by role from the session | `403` | a UI test *and* U3's role matrix |
| Refuse a member's delete | no | `403` | the UI test only proves the control is absent |
| Confirm a delete by slug | the dialog disables Confirm until it matches | `?confirm=` compared to the slug | both, and the API's `400` is rendered |
| Read a report | renders the result | any member role | U4's tests |

**The hidden control is courtesy; the `403` is the rule.** That sentence is in the spec, the
rules and this design, because it is the one thing a reviewer of a UI must never have to guess.

## Rendering customer text

React escapes by default. The single way to defeat that is `dangerouslySetInnerHTML`, so the
control is a ban, not a sanitiser:

```js
// There is no renderer for HTML in this product.
// A test asserts this string appears zero times in frontend/src.
```

A record whose text is `<img src=x onerror=alert(1)>` must appear as those characters. The test
renders it and asserts the DOM contains the text, not an `img` element.

## Secrets in the bundle

`VITE_` variables are public by definition. The allowed set is exactly what the SPA needs to
reach the API and Supabase's publishable key. The build assertion refuses a bundle containing
`service_role`, `sb_secret`, `SUPABASE_SERVICE_ROLE_KEY` or the provider's key prefix — which
catches the mistake at build time instead of after a deploy.

## Downloads

The filename comes from the API's `Content-Disposition`, parsed once in one helper; the fallback
is the fixed string `report`. The blob is created with the server's media type, and the anchor's
`download` attribute uses that name. Nothing user-supplied reaches a header or a path.

## What the SPA cannot protect

The browser is the person's. Devtools can unhide a control; the API still refuses. A screenshot
is a screenshot. The honest claim is narrow: no secret ships, no token leaks through a URL or a
log, and no customer text executes.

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
