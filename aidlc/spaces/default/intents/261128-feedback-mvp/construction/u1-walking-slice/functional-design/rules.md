# Business Rules — u1-walking-slice

**Stage:** Functional Design · **Unit:** U1 `u1-walking-slice` · **Date:** 2026-11-28
**Upstream:** `inception/requirements-analysis/requirements.md`, `inception/user-stories/stories.md`, `inception/contract-design/contract-summary.md`

Rules are technology-agnostic. Each names the requirement it enforces.

```yaml
rules:
  - id: BR1.1
    statement: Only files whose name ends with .csv are read.
    category: validation
    applies_to: ImportRun
    trigger: A run starts over a chosen folder
    logic: IF a file is not a .csv THEN ignore it and do not count it as read
    violation: none — other files are silently excluded from the run
    source: FR2.2
  - id: BR1.2
    statement: A CSV must contain a feedback text column.
    category: validation
    applies_to: ImportRun
    trigger: A file is parsed
    logic: IF no column can be resolved as feedback text THEN the file is reported as unreadable
    violation: named in the per-file result; the run continues
    source: FR2.3
  - id: BR1.3
    statement: Date, rating and customer-name columns are used when present and absent otherwise.
    category: calculation
    applies_to: FeedbackRecord
    trigger: Columns are detected
    logic: IF a date, rating or name column is detected THEN populate it; ELSE leave it empty without failing the row
    violation: row still imported
    source: FR2.3
  - id: BR1.4
    statement: A malformed row is skipped and counted.
    category: validation
    applies_to: FeedbackRecord
    trigger: A row fails validation
    logic: IF a row has no usable text THEN skip it and increment rowsSkipped; ELSE import it
    violation: counted per file, never fatal
    source: FR2.4
  - id: BR1.5
    statement: An unreadable file is named and the run continues.
    category: validation
    applies_to: ImportRun
    trigger: A file cannot be read or decoded
    logic: IF a file cannot be read THEN record it as unreadable and process the remaining files
    violation: run marked partial; the file is named
    source: FR2.2
  - id: BR1.6
    statement: An empty folder and a folder with no readable CSV are different states.
    category: validation
    applies_to: ImportRun
    trigger: A folder is chosen
    logic: IF the folder has no files THEN say so; IF it has files but none is a readable .csv THEN say that instead; Run analysis stays disabled in both
    violation: message differs; no run starts
    source: FR2.7
  - id: BR1.7
    statement: A run where no row is usable ends as no usable records.
    category: policy
    applies_to: ImportRun
    trigger: A run completes with zero imported rows
    logic: IF rowsImported is zero THEN set state to completed_no_usable_records and leave the dashboard unchanged
    violation: distinct terminal state, not a silent success
    source: FR2.7
  - id: BR1.8
    statement: One run at a time per workspace.
    category: constraint
    applies_to: ImportRun
    trigger: Run analysis is pressed
    logic: IF a run for the workspace is in queued, reading or analysing THEN refuse with 409; ELSE start a new run
    violation: refused, no second run created
    source: FR2.5
  - id: BR1.9
    statement: A stalled run is cleared rather than blocking forever.
    category: policy
    applies_to: ImportRun
    trigger: Run analysis is pressed and a run is still non-terminal
    logic: IF the run has shown no progress for 15 minutes THEN mark it failed with cause "stalled" and allow the new run; the same check runs on every poll, so a crash mid-run clears itself without anyone pressing Run analysis
    violation: the workspace is never locked out by a dead run
    source: FR2.5, NFR6
  - id: BR1.10
    statement: A run in progress shows inline progress, not a blank screen.
    category: policy
    applies_to: ImportRun
    trigger: A run is non-terminal while the dashboard is open
    logic: IF the run is queued, reading or analysing THEN show the current phase inline and add the cold-start note after 5 seconds
    violation: a first request never reads as a hang
    source: FR5.4, NFR3
  - id: BR1.11
    statement: When a CSV has no date column, the record takes the run's start time.
    category: calculation
    applies_to: FeedbackRecord
    trigger: A row without a date is imported
    logic: IF the row has no date THEN set submittedAt to the run's startedAt and dateWasMissing to true
    violation: ordering stays defined and the absence is recorded
    source: FR2.3

  - id: BR2.1
    statement: A record with a date is a duplicate when workspace, text and date match an existing record.
    category: constraint
    applies_to: FeedbackRecord
    trigger: A row is imported
    logic: IF a record with the same workspace, text and date exists THEN skip and count it as a duplicate
    violation: skipped and counted, never re-imported
    source: FR2.6
  - id: BR2.2
    statement: A record without a date is a duplicate only within the same file and row position.
    category: constraint
    applies_to: FeedbackRecord
    trigger: A row from a date-less file is imported
    logic: IF workspace, text, file name and row position match an earlier import THEN skip it; ELSE import it even when the text is identical to another row
    violation: identical text in another row or another file is still imported
    source: FR2.6
  - id: BR2.3
    statement: A duplicate is skipped and counted separately from a malformed row.
    category: calculation
    applies_to: ImportRun
    trigger: A row is evaluated
    logic: IF the row is malformed THEN increment rowsSkipped; IF it is a duplicate THEN increment duplicatesSkipped
    violation: the two counts are never merged
    source: FR2.6, FR2.4
  - id: BR2.4
    statement: The duplicate key is derived from content and position.
    category: calculation
    applies_to: FeedbackRecord
    trigger: A record is created
    logic: IF dateWasMissing is false THEN key is workspaceId + normalized text + date; ELSE key is workspaceId + normalized text + sourceFile + sourceRow
    violation: the key is computed once at insert and never recomputed
    source: FR2.6
  - id: BR2.5
    statement: A run that imports nothing because everything was a duplicate is a clean run.
    category: policy
    applies_to: ImportRun
    trigger: A run completes with zero imported rows
    logic: IF duplicatesSkipped is greater than zero THEN state is completed, and BR1.7 does not apply; ELSE state is completed_no_usable_records
    violation: a re-run of an imported folder is never reported as a failure
    source: FR2.6, FR2.7
  - id: BR2.6
    statement: A public submission is analysed by the next run.
    category: policy
    applies_to: FeedbackRecord
    trigger: A run starts
    logic: IF a record has no AnalysisResult for the current run THEN it joins this run's analysis set, whatever its source (csv or public)
    violation: a stored submission or a crashed import is never left unanalysed
    source: FR3.1, FR2.2

  - id: BR3.1
    statement: Email addresses are replaced before any text leaves the system.
    category: policy
    applies_to: FeedbackRecord
    trigger: A record is analysed
    logic: IF the text contains an email address THEN replace it with a placeholder before the call
    violation: analysis refused rather than sent unmasked
    source: FR4.1
  - id: BR3.2
    statement: Phone numbers are replaced before any text leaves the system.
    category: policy
    applies_to: FeedbackRecord
    trigger: A record is analysed
    logic: IF the text contains a phone-shaped number THEN replace it
    violation: analysis refused rather than sent unmasked
    source: FR4.1
  - id: BR3.3
    statement: Handle-style mentions are replaced.
    category: policy
    applies_to: FeedbackRecord
    trigger: A record is analysed
    logic: IF the text contains an @handle THEN replace it
    violation: analysis refused rather than sent unmasked
    source: FR4.1
  - id: BR3.4
    statement: Any run of seven or more digits is replaced.
    category: policy
    applies_to: FeedbackRecord
    trigger: A record is analysed
    logic: IF the text contains seven or more consecutive digits THEN replace the run
    violation: analysis refused rather than sent unmasked
    source: FR4.1
  - id: BR3.5
    statement: A detected customer name is removed from the text sent for analysis.
    category: policy
    applies_to: FeedbackRecord
    trigger: A record with a customer-name column value is analysed
    logic: IF the record has a customer name THEN remove its occurrences from the text before the call; keep the value for display
    violation: analysis refused rather than sent unmasked
    source: FR4.1, FR2.3
  - id: BR3.6
    statement: Masking runs on the only egress path.
    category: policy
    applies_to: AnalysisResult
    trigger: Any analysis call
    logic: IF a call is made to the model THEN it carries only masked text
    violation: no other code path may call the provider
    source: FR4.1, NFR4
  - id: BR3.7
    statement: Submitter and customer identity fields never enter the analysis payload.
    category: policy
    applies_to: FeedbackRecord
    trigger: An analysis payload is assembled
    logic: IF a record carries submitterName, submitterEmail, submitterAddress or customerName THEN none of them is included, even unmasked
    violation: payload build fails rather than including them
    source: FR3.3, FR4.1

  - id: BR4.1
    statement: The provider is chosen by configuration, not code.
    category: policy
    applies_to: AnalysisResult
    trigger: A run starts
    logic: IF the provider setting names Gemini or OpenAI THEN the same code calls it; ELSE refuse the run with a visible cause naming the setting, leaving the rest of the backend running
    violation: analysis runs are refused, not the process
    source: FR4.2
  - id: BR4.2
    statement: Every analysed record gets positive, neutral or negative sentiment.
    category: calculation
    applies_to: AnalysisResult
    trigger: The model returns a result
    logic: IF the score is above +0.05 THEN positive; IF below -0.05 THEN negative; ELSE neutral
    violation: unparsable result is retried once, then surfaced
    source: FR4.3
  - id: BR4.3
    statement: Every analysed record gets exactly one category from the fixed set.
    category: calculation
    applies_to: AnalysisResult
    trigger: The model returns a category
    logic: IF the returned value is in Product, Pricing, Support, Delivery, Billing, Checkout, Login, Usability, Other THEN accept it; ELSE map to Other and record the substitution
    violation: no out-of-set value is ever stored
    source: FR4.4
  - id: BR4.4
    statement: A provider failure is surfaced, never replaced with invented data.
    category: policy
    applies_to: ImportRun
    trigger: The provider errors or times out
    logic: IF the call fails after one retry THEN set the run to failed with the cause and offer retry
    violation: no substitute sentiment or category is written
    source: FR4.4, NFR6

  - id: BR5.1
    statement: Themes group records by category and primary topic.
    category: calculation
    applies_to: Theme
    trigger: A run completes
    logic: IF records share a category, the same polarity and the same primary topic THEN they form one theme; the primary topic is the record's first extracted key phrase, and a record with none groups under its category with the title "General <category> feedback"
    violation: a record joins at most one theme per polarity
    source: FR4.5
  - id: BR5.2
    statement: Themes rank by frequency, then by sentiment intensity.
    category: calculation
    applies_to: Theme
    trigger: A view is requested
    logic: IF two themes differ in last-run mention count THEN the higher count ranks first; ELSE the higher mean absolute sentiment score ranks first
    violation: order is deterministic
    source: FR4.5
  - id: BR5.3
    statement: Every theme with at least two mentions is shown.
    category: calculation
    applies_to: Theme
    trigger: A view is requested
    logic: IF a theme's last-run mention count is at least 2 THEN include it; there is no fixed count
    violation: no artificial top-N cut
    source: FR4.6
  - id: BR5.7
    statement: A view with nothing qualifying says so without hiding the other.
    category: policy
    applies_to: Theme
    trigger: One side of the dashboard has no qualifying theme
    logic: IF one polarity has no theme at or above the threshold THEN that panel shows "No themes met the threshold yet" while the other renders in full
    violation: the loaded side is never blanked
    source: FR5.4
  - id: BR5.8
    statement: The dashboard reads only the last completed run.
    category: constraint
    applies_to: ImportRun
    trigger: The dashboard is requested during or after a run
    logic: IF a run is non-terminal THEN serve the previous completed run; IF none exists THEN serve the empty state
    violation: half-written analysis is never shown
    source: FR5.4, NFR6
  - id: BR5.4
    statement: Theme identity is stable across restarts.
    category: constraint
    applies_to: Theme
    trigger: A theme is created
    logic: IF a theme with the same workspace and title exists THEN reuse its identity; ELSE derive the identity from a content hash, never from a salted runtime hash
    violation: identity survives a restart
    source: FR4.5, NFR6
  - id: BR5.5
    statement: Trends compare consecutive runs.
    category: calculation
    applies_to: TrendPoint
    trigger: A dashboard is requested after a run
    logic: IF a previous run exists THEN report each theme whose frequency changed with direction and percentage; ELSE say there is nothing to compare
    violation: an empty chart is never drawn in place of the message
    source: FR4.7
  - id: BR5.6
    statement: Every theme in the complaint view gets one ranked recommendation.
    category: calculation
    applies_to: Recommendation
    trigger: A run completes
    logic: IF a theme is in the complaint view THEN emit one action naming that theme and its evidence, ordered by the theme's rank; ELSE none
    violation: a theme without an action is a defect, not a display choice
    source: FR4.8, FR5.3
  - id: BR6.4
    statement: The empty dashboard explains the first action.
    category: policy
    applies_to: Workspace
    trigger: No completed run exists
    logic: IF no run has completed THEN show the empty state naming the folder step and the Run analysis action
    violation: a blank dashboard is a defect
    source: FR5.4

  - id: BR6.1
    statement: CSAT is derived from sentiment and labelled as a proxy.
    category: calculation
    applies_to: Theme
    trigger: The dashboard is requested
    logic: IF records exist THEN CSAT is the share of positive records as a percentage; ELSE show n/a
    violation: never shown as a surveyed rating
    source: FR5.1, FR6.3
  - id: BR6.2
    statement: NPS is derived from sentiment and labelled as a proxy.
    category: calculation
    applies_to: Theme
    trigger: The dashboard is requested
    logic: IF records exist THEN NPS is the positive share minus the negative share, reported on a −100 to +100 scale; ELSE show n/a
    violation: never shown as a surveyed recommendation score
    source: FR5.1, FR6.3
  - id: BR6.3
    statement: The sentiment score is the mean of record scores.
    category: calculation
    applies_to: Theme
    trigger: The dashboard is requested
    logic: IF records exist THEN average their scores; ELSE show n/a
    violation: an empty set never reports zero as if measured
    source: FR5.1

  - id: BR7.1
    statement: Every workspace-scoped call validates a session.
    category: authorization
    applies_to: Workspace
    trigger: A request arrives
    logic: IF the request carries no valid session THEN refuse with 401, except the public submission route
    violation: 401, no data returned
    source: NFR1
  - id: BR7.2
    statement: Roles gate each action.
    category: authorization
    applies_to: Membership
    trigger: A protected action is attempted
    logic: IF the caller is owner THEN all actions; IF admin THEN members, run and read, but not delete; IF member THEN read only
    violation: 403 with a visible message
    source: FR1.3
  - id: BR7.3
    statement: Every read and write is scoped to the caller's workspace.
    category: authorization
    applies_to: Workspace
    trigger: Any workspace-scoped operation
    logic: IF the row's workspace differs from the caller's THEN it is invisible and unwritable
    violation: treated as not found, never returned
    source: NFR2, FR1.4
  - id: BR7.4
    statement: The public submission is the only unauthenticated write.
    category: authorization
    applies_to: FeedbackRecord
    trigger: A public request arrives
    logic: IF the route is the public submission THEN allow the write, bind it to the workspace in the URL, and return an acknowledgement only
    violation: any read attempt is refused
    source: FR3.5, NFR1

  - id: BR7.5
    statement: A refused or invalid input names the field and keeps what was typed.
    category: validation
    applies_to: Membership
    trigger: A form is submitted with an invalid value
    logic: IF a value is missing or invalid THEN name the field in the error and preserve every other value the caller sent
    violation: a generic error replaces the specific one
    source: FR1.1, NFR5
  - id: BR4.5
    statement: Polarity follows sentiment, and neutral belongs to neither view.
    category: calculation
    applies_to: Theme
    trigger: Records are grouped into themes
    logic: IF a record's sentiment is negative THEN it counts as complained; IF positive THEN loved; IF neutral THEN it joins no theme but still counts in the three figures
    violation: a neutral record is never counted as a complaint
    source: FR4.5, FR4.6
  - id: BR1.12
    statement: Every run keeps a per-file result.
    category: calculation
    applies_to: ImportRun
    trigger: A file is processed
    logic: IF a file is read THEN record its name, outcome (ok/partial/unreadable), rowsImported and rowsSkipped on the run; a failed run also records its cause
    violation: the poller always has a file list and an error to show
    source: FR2.4, FR2.7
  - id: BR7.6
    statement: Sign-up and sign-in issue a session.
    category: authorization
    applies_to: Membership
    trigger: Credentials are submitted
    logic: IF the credentials are valid THEN a session token is issued and returned; ELSE the specific field is named and no session is issued
    violation: 401 with the field named
    source: FR1.1
  - id: BR7.7
    statement: Creating a workspace makes the caller its owner.
    category: authorization
    applies_to: Workspace
    trigger: A workspace is created
    logic: IF a signed-in caller creates a workspace THEN write an owner membership for that caller in the same transaction
    violation: a workspace always has exactly one owner member
    source: FR1.2
  - id: BR7.8
    statement: An existing member is not invited twice.
    category: validation
    applies_to: Membership
    trigger: An invite is submitted
    logic: IF the address already belongs to the workspace THEN refuse with a message and create no row
    violation: 409, no duplicate membership
    source: FR1.3
  - id: BR5.9
    statement: The two views are presented with equal weight.
    category: policy
    applies_to: Theme
    trigger: The dashboard renders
    logic: IF both views render THEN their headings sit at the same level and neither is collapsed by default
    violation: one view is never hidden behind the other
    source: FR5.2
  - id: BR8.1
    statement: Health reports connectivity from a real query.
    category: policy
    applies_to: Workspace
    trigger: The health endpoint is called
    logic: IF a trivial query succeeds THEN database_connected is true; ELSE false
    violation: a constructed client never reports healthy
    source: NFR9
  - id: BR8.2
    statement: Failures stay visible.
    category: policy
    applies_to: ImportRun
    trigger: Any failure
    logic: IF something fails THEN log it with context and surface it in the product with an action
    violation: no silent catch
    source: NFR6
  - id: BR8.3
    statement: No personal data appears in logs, URLs or error bodies.
    category: policy
    applies_to: FeedbackRecord
    trigger: Anything is logged or returned as an error
    logic: IF a value is an email, phone, handle or name THEN it is excluded from logs, URLs and error payloads
    violation: redacted before write
    source: NFR4
```

## Rules summary

| Group | Theme | Where it applies |
|---|---|---|
| BR1 | Ingestion: file selection, parsing, per-file errors, single run, stall recovery | WF2 steps 1–6, 11 |
| BR2 | Duplicate identity, key derivation, clean re-runs | WF2 step 6 |
| BR3 | Masking and the analysis payload | WF2 step 7 |
| BR4 | Provider selection, sentiment, category, failure | WF2 steps 7–10 |
| BR5 | Theme grouping, ranking, threshold, trends, recommendations, view honesty | WF2 step 9, WF3 |
| BR6 | Three satisfaction figures, all proxies, and the empty state | WF3 |
| BR7 | Session, roles, tenant scope, the public write, input errors | WF1, WF3 step 1, WF2 failure paths |
| BR8 | Health, visible failure, no personal data in logs | WF2 failure paths, WF4 |

The counts live in the YAML block above, which is the source of truth; this table says where each group bites rather than repeating a number that can drift. BR3 is the one that must never be bypassed: it is the only place the system lets text out.
