# Business Rules — u5-web-client

BR12 covers the client. It continues U1's BR1–BR8, U2's BR9, U3's BR10 and U4's
BR11; those are borrowed, cited and never restated. The rules below are the ones
the client owns: which surfaces exist, what each state says, who sees which
control, what the client is allowed to decide, and what it must never decide.

The line this Unit exists on: **the client may decide what to render; it may not
decide what is true.** Every rule here either keeps it on that side of the line or
makes a state visible that would otherwise be inferred.

```yaml
rules:
  - id: BR12.1
    statement: A surface ships only when every request it makes is named by a contract, and it renders only rows a response returned.
    category: constraint
    applies_to: Surface
    trigger: A route is added to the router, or a list is rendered
    logic: IF every call in the surface's list is a path in C1, C3, C4 or C9 THEN route and link it; ELSE it is out of v1 and is neither routed nor linked nor stubbed; and IF a row would appear in a list THEN it came from a response, never from a fixture, a seed or a default
    violation: no screen can 404 because a route it needs was never agreed, and no screen shows a person or a record the API never sent
    source: FR5.4, FR6.2, FR7.1, AC1.6.1, U3 no-invite decision (D10)

  - id: BR12.2
    statement: The global shell is rendered once, by the layout, and no page draws its own header, navigation or workspace selector.
    category: constraint
    applies_to: Surface
    trigger: Any authenticated surface renders
    logic: IF the surface's shell is full THEN it renders inside the layout, which owns the header, the three navigation items, the skip link, the announcement region and the account menu; ELSE it renders bare with no navigation at all
    violation: navigation can never disagree with itself between screens
    source: FR5.4, NFR5, AC4.4.1

  - id: BR12.3
    statement: A data-bearing surface renders exactly one screen state at a time.
    category: constraint
    applies_to: ScreenState
    trigger: A surface renders or a response arrives
    logic: IF the surface is fetching and has no previous data THEN loading; ELSE IF the fetch failed THEN error; ELSE IF the payload reports empty THEN empty; ELSE IF some panels have data and others do not THEN partial; ELSE populated
    violation: a person never sees a spinner laid over stale numbers, or a blank table with no explanation
    source: FR5.4, AC2.5.1, AC2.5.4

  - id: BR12.4
    statement: An empty state names the next action and renders the control that performs it, or names who can perform it when the caller cannot.
    category: presentation
    applies_to: ScreenState
    trigger: A surface would render empty
    logic: IF the caller's RoleProjection permits the action THEN render the empty sentence plus that control; ELSE render the sentence plus the role that can do it
    violation: an empty screen is never a dead end and never a button that refuses when pressed
    source: FR5.4, BR6.4, AC2.5.1, AC1.3.7

  - id: BR12.5
    statement: A partly successful result renders both halves, each with its own sentence.
    category: presentation
    applies_to: ScreenState
    trigger: One panel or view has data and another does not
    logic: IF one side of a comparison is empty THEN render the loaded side with its data and the empty side with its own explanation, and mark the surface partial; never collapse the pair into one verdict
    violation: a half-successful run is never presented as a success or as a blank page
    source: FR5.4, BR5.4, AC2.5.3

  - id: BR12.6
    statement: An error state says what failed, offers one recovery action, and shows no substitute data.
    category: presentation
    applies_to: ScreenState
    trigger: A request fails
    logic: IF the response carries detail.message THEN render that sentence verbatim; ELSE render a sentence naming the failed action; render at most one remedy control; leave every previously loaded figure exactly as it was or hide it — never replace it with zeroes or invented values
    violation: a failure can never be mistaken for a result, and retry is never a dead label
    source: NFR6, BR8.2, AC2.5.2

  - id: BR12.7
    statement: The role is the one the API returned for the active workspace, and capabilities are derived from it by one lookup table.
    category: constraint
    applies_to: RoleProjection
    trigger: The shell renders, or the active workspace changes
    logic: IF GET /workspaces returned a role for the active workspace THEN project capabilities from it through the single table; ELSE render no role-dependent control at all until it does
    violation: no member is ever shown an owner's control, and no role is ever defaulted from absent data
    source: FR1.3, AC1.2.3, AC1.2.4, AC1.6.3

  - id: BR12.8
    statement: Hiding a control is presentation, and the API is the enforcement.
    category: policy
    applies_to: RoleProjection
    trigger: A role-dependent action exists, or is invoked anyway
    logic: IF the role lacks the capability THEN do not render the control; IF the route is called regardless, because a stale screen or a hand-built request reached it, THEN render the API's 403 sentence and change nothing else
    violation: no client-side check is ever the only thing standing between a member and an action
    source: FR1.3, FR7.2, AC1.6.4, AC4.2.2

  - id: BR12.9
    statement: A refusal leaves the screen as it was and shows the API's own sentence.
    category: interaction
    applies_to: ScreenState
    trigger: A 401, 403 or 409 is answered
    logic: IF the response carries detail.message THEN show it in place, keep typed values and loaded rows, and offer no automatic retry; a 401 is the one exception and follows BR12.24
    violation: a refusal never clears a form, invents a success, or retries itself in a loop
    source: BR7.5, AC1.6.4, AC7.2.2

  - id: BR12.10
    statement: The capability matrix exists once in the client.
    category: constraint
    applies_to: RoleProjection
    trigger: A screen needs to know whether a control applies
    logic: IF a screen needs a capability THEN it asks the projection; a screen may not compare a role string itself
    violation: two screens can never disagree about who may export or delete
    source: FR1.3, BR10.2, BR10.9

  - id: BR12.11
    statement: The dashboard renders the aggregate response and never fetches the record set to compute its own figures.
    category: constraint
    applies_to: Surface
    trigger: The dashboard loads
    logic: IF the dashboard renders THEN it reads GET /dashboard alone, and every figure, view, rank and count is the response's own; records are fetched only by the feedback surface
    violation: the dashboard's cost does not grow with the workspace's record count
    source: NFR3, FR5.1, FR5.2, FR5.3

  - id: BR12.12
    statement: The records list pages at the contract's size, and its search and filters say they apply to the page in hand.
    category: constraint
    applies_to: RecordsPage
    trigger: The feedback surface loads, or a filter changes
    logic: IF the surface loads THEN request page and size=50 exactly as C1 defines; apply search and the two filters to the returned rows only, label the controls "this page", and show the filtered count beside the total
    violation: a page-filtered list is never presented as a workspace-wide search
    source: FR5.4, C1, AC1.5.1

  - id: BR12.13
    statement: A run is watched by polling, and the watch tells the truth about waiting versus failing.
    category: interaction
    applies_to: RunWatch
    trigger: A run is accepted, or a watch is resuming after a reload
    logic: POLL GET /feedback/runs/{runId} every 5 s; after 5 s without a change to state or counts add the cold-start sentence; after three consecutive poll failures stop polling, clear the stored run id and say the status could not be read; stop on any terminal state and refresh the dashboard once
    violation: a run never reads as hung, and a broken run id never polls forever behind a spinner
    source: NFR3, BR1.9, BR1.10, C1

  - id: BR12.14
    statement: While a run is live, no result from the previous run is on screen.
    category: presentation
    applies_to: ScreenState
    trigger: A run is live and the dashboard is open
    logic: IF a run is live THEN hide every panel, figure and theme list, render the run bar with the elapsed clock in their place, and load the results only when the stream reaches a terminal state; ELSE render the loaded results
    violation: a number on screen during a run is never from the previous run
    source: FR5.4, BR1.10, and the person's stated rule — "until the streaming ends, I don't want to see the output" (2026-11-29)

  - id: BR12.14b
    statement: AC2.5.4's "inline loading state" is read narrowly, and the reading is recorded.
    category: constraint
    applies_to: ScreenState
    trigger: A run is live
    logic: ALWAYS treat the run bar as the inline state that does not replace the page, and treat the panels as withheld until the run ends; the page shell, header and navigation stay
    violation: the reading is never silently widened back to "keep the old numbers visible"
    source: AC2.5.4, recorded as a decision rather than inferred

  - id: BR12.15
    statement: The elapsed clock ticks inside the progress component, not in the page that owns the lists.
    category: constraint
    applies_to: RunWatch
    trigger: A run is live
    logic: IF a run is live THEN the interval lives in the run bar, which is the only subtree it re-renders; the dashboard performs one fetch per entry and one refresh per terminal state
    violation: no recommendation or theme list re-renders twice a second because a timer was placed too high in the tree
    source: NFR3

  - id: BR12.16
    statement: A file is fetched as a blob with the bearer token and saved from it.
    category: constraint
    applies_to: DownloadJob
    trigger: A download control is pressed
    logic: IF the file is requested THEN fetch it through the authenticated client with responseType blob, take the filename from Content-Disposition, create an object URL, click a detached anchor and revoke the URL; never point an anchor at the API, because an anchor cannot carry the token and would put it in a URL if it tried
    violation: no download 401s while the screen looks signed in, and no token ever appears in a URL
    source: FR6.2, FR7.1, NFR4, AC4.3.3

  - id: BR12.17
    statement: A download has three visible states and its failure is recoverable in place.
    category: interaction
    applies_to: DownloadJob
    trigger: A download control is pressed, or the request answers
    logic: IF preparing THEN disable that control and show a preparing label; IF the blob arrives THEN save it and return the control to idle; IF it fails THEN keep the control enabled, show the API's sentence beside it and label the control Retry
    violation: a slow report never looks like a dead button, and a failed one never looks like a delivered file
    source: FR6.1, FR6.2, NFR6

  - id: BR12.18
    statement: Every interactive element is a native control with a visible focus ring that no component may suppress.
    category: constraint
    applies_to: Surface
    trigger: Any control renders
    logic: IF an element is interactive THEN it is a button, an anchor, an input, a select or a textarea; focus is drawn by the one :focus-visible rule in index.css at 3 px and 3:1 in both themes; a component may not set outline-none without an equivalent ring, and a source scan fails the build's test run if one does
    violation: a keyboard user never loses their place and never meets a div that pretends to be a button
    source: NFR5, AC4.4.1

  - id: BR12.19
    statement: No state is carried by colour alone.
    category: constraint
    applies_to: Surface
    trigger: Sentiment, category, file outcome or trend direction renders
    logic: IF a tone is rendered THEN it carries a word and, where an icon is used, an aria-hidden icon beside that word; the tint is decoration on top of the word
    violation: a colour-blind or monochrome reader still reads every state correctly
    source: NFR5, AC4.4.4

  - id: BR12.20
    statement: Contrast belongs to the token, not to the screen.
    category: constraint
    applies_to: ThemeChoice
    trigger: Any text, border, focus ring or control surface is coloured
    logic: IF a colour is applied to content THEN it comes from a semantic token resolved by a CSS variable per theme, whose pair is measured at 4.5:1 for text and 3:1 for non-text in both themes; a raw palette utility on text is not used
    violation: a failing pair is fixed once where it is defined, and cannot be waived screen by screen
    source: NFR5, AC4.4.4

  - id: BR12.21
    statement: Structure is real structure, and announcements go through one region.
    category: constraint
    applies_to: Announcement
    trigger: Any surface renders
    logic: IF a surface renders THEN it has one h1 and h2 panels inside section elements labelled by their heading, native table markup for tabular data, the skip link as the first focusable element, aria-current on the active navigation item, and exactly one aria-live region owned by the shell
    violation: heading navigation, table navigation and status announcements all work without a second structure invented per screen
    source: NFR5, AC4.4.1, AC4.4.4

  - id: BR12.22
    statement: The layout works from 320 px to 1440 px with nothing clipped and nothing stretched.
    category: constraint
    applies_to: Surface
    trigger: Any surface renders at any width
    logic: IF the viewport is below 768 px THEN one column, navigation behind a menu button, and tables either stack or scroll inside a labelled focusable region; IF 1024 px or wider THEN the two theme panels sit side by side; the content column is capped at 1240 px and every target is at least 44 px
    violation: no control is unreachable at 320 px and no line of text runs the full width of a 1440 px monitor
    source: NFR8, AC4.4.2, AC4.4.3

  - id: BR12.23
    statement: The active workspace is one the API returned in this session.
    category: validation
    applies_to: SessionBoot
    trigger: The app boots, or a workspace is selected
    logic: IF a stored workspace id appears in GET /workspaces THEN use it; ELSE fall back to the first returned workspace; IF none is returned THEN status is no-workspace and every workspace surface redirects to S2
    violation: a stale id is never sent as the workspace header and an empty account never renders an empty dashboard as if it had data
    source: FR1.2, FR1.4, BR7.3

  - id: BR12.24
    statement: An expired session is a single trip to the sign-in screen.
    category: interaction
    applies_to: SessionBoot
    trigger: A response is 401
    logic: IF a 401 arrives THEN clear the token, remember the current path in memory, navigate to S1 once and do not retry the failed request; IF the person signs in again THEN return them to that path
    violation: an expired session never becomes an endless spinner or a redirect loop
    source: NFR1, BR7.1, AC4.2.2

  - id: BR12.25
    statement: Nothing a person typed or a customer wrote appears in a URL.
    category: constraint
    applies_to: Surface
    trigger: Any navigation or request is built
    logic: IF a value comes from a form, a record or a filter THEN it stays in memory or in a request body; the workspace is named by an id in a header or a path segment; no search term, address, name or message is placed in a query string
    violation: a copied link never carries a customer's words or address
    source: NFR4, AC4.3.3

  - id: BR12.26
    statement: The public page owns its copy, including the sentence that name and email are optional and are not analysed.
    category: presentation
    applies_to: PublicPage
    trigger: The public form renders
    logic: IF the form renders THEN the sentence sits with the fields, is referenced by the form's aria-describedby, and the two fields are labelled "optional" in their own labels; the sentence is not a footnote and not a tooltip
    violation: a visitor can always read what happens to their details before typing, by sight or by screen reader
    source: FR3.3, AC3.2.1

  - id: BR12.27
    statement: The public submit waits 45 seconds and renders its refusal from the body.
    category: interaction
    applies_to: PublicPage
    trigger: The form is submitted, or the route answers 429
    logic: IF the request is made THEN allow 45 s before reporting failure, so a cold instance is not mistaken for a broken page; IF 429 THEN read the wait from detail.retrySeconds or detail.message and render it as a time; never depend on the Retry-After header alone
    violation: a visitor is never told they failed when they only waited, and never told to retry with no time
    source: FR3.4, AC3.3.1, C2/C9 amendment (D4)

  - id: BR12.28
    statement: The public page shows the business's name and the form, and nothing else about the workspace.
    category: constraint
    applies_to: PublicPage
    trigger: The public page loads, or a submission is accepted
    logic: IF the page is served THEN render the workspace display name as the title and the three fields; IF the route answers 404 THEN render "This link is not active." and name no workspace; on 201 render an acknowledgement sentence carrying no id, count or record
    violation: an anonymous page never becomes a directory of businesses and never becomes a read path
    source: FR3.5, BR9.5, AC3.1.3, AC3.1.4

  - id: BR12.29
    statement: The Team screen offers no invitation in v1 and says so once.
    category: policy
    applies_to: Surface
    trigger: The Team surface renders
    logic: IF the surface renders THEN show the member list, the role controls and the removal controls for owner and admin, and one sentence stating that invitations are not part of this release; no invite form is rendered and no route is called
    violation: no form posts to a capability that cannot create a member
    source: FR1.3, U3 scope decision of 2026-11-29, AC1.2.1 (deferred, owner u3-team-and-data)

  - id: BR12.30
    statement: The owner row offers no role control and no removal, and Leave appears only for a non-owner.
    category: policy
    applies_to: RoleProjection
    trigger: The member list renders
    logic: IF the row's role is owner THEN render no select and no remove; IF the caller's role is admin or member THEN render Leave for their own row; the owner never sees Leave
    violation: the one person who can administer and delete the workspace is never offered a way to strand it
    source: FR1.3, BR10.1, BR10.3

  - id: BR12.31
    statement: Deletion requires the slug typed exactly, names what is removed, traps focus, and lands on the sign-in screen once it succeeds.
    category: interaction
    applies_to: Surface
    trigger: The owner presses Delete workspace, confirms, or the API answers
    logic: IF the dialog opens THEN it takes focus, traps it, closes on Escape and returns focus to the trigger, and its body names the records, issues, recommendations and reports that go; IF 204 THEN clear the workspaces in memory, select none and navigate to S1 with "Workspace deleted."; IF 400 or 403 THEN keep the dialog open and show the field or role sentence
    violation: a mis-click cannot delete a business, and a deleted workspace never lingers in the client's state
    source: FR7.2, BR10.9, BR10.11, AC1.6.2, AC7.2.3
```

## Rules summary

| Group | Rules | Covers |
|---|---|---|
| Surfaces and shell | BR12.1, BR12.2 | FR5.4 |
| The five states | BR12.3, BR12.4, BR12.5, BR12.6 | FR5.4, NFR6 |
| Roles | BR12.7, BR12.8, BR12.9, BR12.10, BR12.30 | FR1.3, FR7.1, FR7.2 |
| Data and performance | BR12.11, BR12.12, BR12.13, BR12.14, BR12.15 | NFR3, AC2.5.4 |
| Downloads | BR12.16, BR12.17 | FR6.1, FR6.2 |
| Accessibility and layout | BR12.18, BR12.19, BR12.20, BR12.21, BR12.22 | NFR5, NFR8 |
| Session and privacy | BR12.23, BR12.24, BR12.25 | NFR1, NFR4 |
| Public page | BR12.26, BR12.27, BR12.28 | FR3.1–FR3.5 |
| Team and deletion | BR12.29, BR12.31 | FR1.3, FR7.2 |

## Order of enforcement

1. Boot resolves a session and an active workspace (BR12.23, BR12.24); no
   workspace surface renders before it does.
2. The role projection is computed once (BR12.7, BR12.10) and every control asks it
   (BR12.8).
3. A surface then renders exactly one state (BR12.3), with its state-specific rules
   (BR12.4, BR12.5, BR12.6) and its surface-specific ones (BR12.11–BR12.17,
   BR12.26–BR12.31).
4. Accessibility and layout rules hold across all of the above (BR12.18–BR12.22) —
   they are conventions of the components, not a pass performed afterwards.

## What is borrowed, not restated

| Rule | Owner | How this Unit uses it |
|---|---|---|
| BR1.6 an empty folder and a folder with no readable CSV are different states | U1 | The folder dialog renders both messages from the same distinction, and keeps Run analysis disabled |
| BR1.8 one run at a time | U1 | The Run control is disabled while a watch is live; a 409 is rendered, not retried |
| BR1.10 inline progress | U1 | BR12.13 and BR12.14 are the client's half of it |
| BR1.12 every run keeps a per-file result | U1 | The feedback surface renders `files[]` as given |
| BR5.9 the two views are presented with equal weight | U1 | The client renders them as two same-level panels, same width, neither collapsed |
| BR5.4 a view with nothing qualifying says so without hiding the other | U1 | BR12.5 |
| BR6.1–BR6.3 the figures are sentiment-derived | U1 | The adjacent note is BR12.19's text-plus-tone rule applied to a figure |
| BR6.4 the empty dashboard explains the first action | U1 | BR12.4 |
| BR7.2 roles gate each action | U1 | BR12.7–BR12.10 project it; they do not enforce it |
| BR7.5 a refused input names the field and keeps what was typed | U1 | BR12.9 |
| BR8.2 failures stay visible | U1 | BR12.6 and BR12.13 |
| BR8.3 no personal data in URLs or error bodies | U1 | BR12.25 |
| BR9.5 the acknowledgement carries no workspace data | U2 | BR12.28 renders the sentence and nothing else |
| BR9.12 the door is 64-bit and closed until opened | U2 | The client does not re-enforce it: the page renders the 404 it is given, and the link affordance carries the caveat (D5) |
| BR10.2 / BR10.6 / BR10.9 the role matrix, export and deletion | U3 | BR12.7, BR12.8, BR12.30, BR12.31 render one matrix; the API refuses |

## What this Unit enforces that no backend rule can

Three things are true only of the client, and none of them is a business rule the
backend could hold:

1. **Which state is on screen** (BR12.3). The backend returns a payload; it cannot
   know whether the person is looking at a stale run or a fresh one.
2. **What a refusal did to the form** (BR12.9). Keeping typed values and not
   retrying are client behaviours with no server observable.
3. **Keyboard, focus and announcement order** (BR12.18, BR12.21). No response body
   carries them.

That is the whole scope of the client's authority, and BR12.8 is the fence around
it.
