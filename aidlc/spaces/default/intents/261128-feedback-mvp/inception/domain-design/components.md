# Component Catalogue — Feedback AI MVP

**Stage:** Domain Design · **Date:** 2026-11-28
**Upstream:** `inception/requirements-analysis/requirements.md`, `inception/user-stories/stories.md`, `codekb/AI-Feedback-Intelligence-System/architecture.md`, `codekb/AI-Feedback-Intelligence-System/component-inventory.md`, `inception/practices-discovery/team-practices.md`

Components follow the module boundaries the scan found, minus the ones v1 drops (`inception/reverse-engineering/v1-feature-relevance.md`). Persistence and the model provider are dependencies, not components.

```yaml
components:
  - name: WebClient
    summary: Browser single-page application that renders every screen.
    behaviour: >
      Renders sign-in, workspace setup, dashboard, feedback, team and the public form.
      Hides controls the signed-in role may not use: a member never sees Run analysis,
      export or delete; an admin never sees delete. Sends the session token on every
      call. Holds no store of record; only UI state and the theme choice.
    responsibilities:
      - Screen rendering and client-side state
      - Role-based visibility of controls
      - Theme selection and persistence
    depends_on:
      - component: IdentityAccess
        interaction: sign-in, session, workspace and member data
        style: sync
      - component: FeedbackIntake
        interaction: folder runs and public submissions
        style: sync
      - component: IssueTracking
        interaction: themes for both dashboard views
        style: sync
      - component: RecommendationEngine
        interaction: ranked recommendations
        style: sync
      - component: TrendAnalysis
        interaction: trend changes between runs
        style: sync
      - component: ReportingExport
        interaction: PDF and CSV downloads
        style: sync
    dependents: []
    external_dependencies: []
    entities: []

  - name: IdentityAccess
    summary: Authentication, workspaces, membership, roles and workspace deletion.
    behaviour: >
      Validates the session server-side on every workspace-scoped request and refuses
      unauthenticated callers with 401. Enforces one business per workspace: no read or
      write crosses a workspace boundary. Owner manages members and deletes the
      workspace; admin manages members and runs analysis; member reads only. The public
      submission path is the single documented exception, and it may write but never read.
      On deletion it removes the workspace and its memberships, then emits a
      WorkspaceDeleted event; every other component removes the entities it owns for
      that workspace when it receives it.
    responsibilities:
      - Sign-up, sign-in and session validation
      - Workspace creation and deletion
      - Membership and role assignment
      - Tenant scoping for every other component
    depends_on: []
    dependents:
      - component: WebClient
        interaction: sign-in, session, workspace and member data
      - component: FeedbackIntake
        interaction: the workspace a record belongs to
      - component: IssueTracking
        interaction: workspace scope for themes
      - component: RecommendationEngine
        interaction: workspace scope for recommendations
      - component: TrendAnalysis
        interaction: workspace scope for trends
      - component: ReportingExport
        interaction: workspace scope and role check before export or delete
    external_dependencies:
      - name: Supabase Auth
        kind: third-party-api
        purpose: credential storage and token issuance
      - name: PostgreSQL
        kind: database
        purpose: users, workspaces, memberships and the store of record
    entities:
      - name: User
        identifier: userId
        attributes: [email, displayName, createdAt]
      - name: Workspace
        identifier: workspaceId
        attributes: [name, ownerUserId, createdAt]
        references:
          - entity: User
            owned_by: IdentityAccess
            relationship: each workspace has exactly one owner
      - name: Membership
        identifier: membershipId
        attributes: [role, invitedAt, joinedAt]
        references:
          - entity: Workspace
            owned_by: IdentityAccess
            relationship: each membership belongs to one workspace
          - entity: User
            owned_by: IdentityAccess
            relationship: each membership belongs to one user

  - name: FeedbackIntake
    summary: Reads the chosen CSV folder and accepts public submissions as feedback records.
    behaviour: >
      Reads every readable .csv file in the chosen folder when a run starts and ignores
      other files. A feedback text column is required; date, rating and customer-name
      columns are detected when present and the name is stored for display only. A
      malformed row is skipped and counted; an unreadable file is named while the run
      continues. Re-running is idempotent: a duplicate is skipped and counted, using
      workspace plus text plus date, or workspace plus text plus file and row position
      when there is no date. One run at a time. A public submission is limited to five
      per source address per hour and the sixth is refused with HTTP 429; the submitter's
      address, name and email are stored on the record, and the name and email are never
      passed to analysis. On a WorkspaceDeleted event it removes that workspace's records
      and runs.
    responsibilities:
      - Folder selection, per-file reading and error reporting
      - Column detection and row validation
      - Duplicate detection
      - Public submission intake
    depends_on:
      - component: IdentityAccess
        interaction: the workspace a record belongs to, and the public-form exception
        style: sync
      - component: TextAnalysis
        interaction: analyse each accepted record
        style: sync
    dependents:
      - component: WebClient
        interaction: folder runs and public submissions
      - component: IssueTracking
        interaction: record identity for theme mentions
      - component: TrendAnalysis
        interaction: the run a trend point is computed from
    external_dependencies:
      - name: PostgreSQL
        kind: database
        purpose: feedback records and import runs
    entities:
      - name: FeedbackRecord
        identifier: feedbackId
        attributes: [text, submittedAt, rating, customerName, submitterName, submitterEmail, submitterAddress, source, dedupeKey]
        references:
          - entity: Workspace
            owned_by: IdentityAccess
            relationship: each record belongs to one workspace
      - name: ImportRun
        identifier: runId
        attributes: [startedAt, finishedAt, filesRead, rowsImported, rowsSkipped, duplicatesSkipped, outcome]
        references:
          - entity: Workspace
            owned_by: IdentityAccess
            relationship: each run belongs to one workspace

  - name: TextAnalysis
    summary: Masks personal data, calls the model, and returns sentiment and a category per record.
    behaviour: >
      The only path out of the system. Replaces email addresses, phone numbers, @handles,
      any run of seven or more digits, and a detected customer name before any text is
      sent. Calls an OpenAI-compatible API, so Gemini and OpenAI work by changing one
      provider setting. Returns positive, neutral or negative sentiment, and exactly one
      category from the fixed set Product, Pricing, Support, Delivery, Billing, Checkout,
      Login, Usability, Other. A provider failure is surfaced, never replaced with
      plausible data.
    responsibilities:
      - Personal-data masking
      - Model invocation and response validation
      - Sentiment and category assignment
    depends_on: []
    dependents:
      - component: FeedbackIntake
        interaction: analyse each accepted record
      - component: IssueTracking
        interaction: sentiment and category per record for grouping
    external_dependencies:
      - name: OpenAI-compatible model API
        kind: third-party-api
        purpose: sentiment and category inference
      - name: PostgreSQL
        kind: database
        purpose: analysis results
    entities:
      - name: AnalysisResult
        identifier: analysisId
        attributes: [feedbackId, sentiment, sentimentScore, category, provider, analysedAt]

  - name: IssueTracking
    summary: Groups complaints into themes and ranks them by frequency, then sentiment intensity.
    behaviour: >
      Groups negative records by category and primary topic into themes with a stable
      identity derived from workspace and title, so a theme survives a restart. Ranks by
      mention count first and sentiment intensity as the tie-break. Shows every theme
      above the frequency threshold, with no fixed count. Keeps loved themes on the same
      ranking basis for the other view. Records which feedback records support each theme,
      so a mention count can be recomputed and a theme can open into its records. Computes
      the three satisfaction figures from the same analysis results. On a WorkspaceDeleted
      event it removes that workspace's themes and mentions.
    responsibilities:
      - Theme grouping and stable identity
      - Ranking and threshold
      - Both dashboard views as read projections
    depends_on:
      - component: IdentityAccess
        interaction: workspace scope
        style: sync
      - component: TextAnalysis
        interaction: sentiment and category per record
        style: sync
      - component: FeedbackIntake
        interaction: the records each theme mentions
        style: sync
    dependents:
      - component: WebClient
        interaction: themes for both dashboard views
      - component: RecommendationEngine
        interaction: themes to act on
      - component: TrendAnalysis
        interaction: theme frequencies to compare
      - component: ReportingExport
        interaction: themes for the report
    external_dependencies:
      - name: PostgreSQL
        kind: database
        purpose: themes, their mentions and the satisfaction figures
    entities:
      - name: Theme
        identifier: themeId
        attributes: [title, category, polarity, mentionCount, firstSeenAt, lastSeenAt]
        references:
          - entity: Workspace
            owned_by: IdentityAccess
            relationship: each theme belongs to one workspace
      - name: ThemeMention
        identifier: mentionId
        attributes: [feedbackId, polarity, weight]
        references:
          - entity: Theme
            owned_by: IssueTracking
            relationship: each mention supports one theme
          - entity: FeedbackRecord
            owned_by: FeedbackIntake
            relationship: each mention points to one feedback record

  - name: RecommendationEngine
    summary: Produces one evidence-grounded action per theme.
    behaviour: >
      Emits a ranked recommendation for each theme in the top-bad view, naming the theme
      it addresses and the evidence behind it. Every category in the fixed set has an
      action in the playbook, so no theme falls through to a generic default. On a
      WorkspaceDeleted event it removes that workspace's recommendations.
    responsibilities:
      - Playbook of actions per category
      - Ranking and evidence sentence
    depends_on:
      - component: IssueTracking
        interaction: themes to act on
        style: sync
      - component: IdentityAccess
        interaction: workspace scope
        style: sync
    dependents:
      - component: WebClient
        interaction: ranked recommendations
      - component: ReportingExport
        interaction: recommendations for the report
    external_dependencies:
      - name: PostgreSQL
        kind: database
        purpose: recommendations and their state
    entities:
      - name: Recommendation
        identifier: recommendationId
        attributes: [action, evidence, status, createdAt]
        references:
          - entity: Theme
            owned_by: IssueTracking
            relationship: each recommendation addresses one theme

  - name: TrendAnalysis
    summary: Compares consecutive runs and names themes whose frequency changed.
    behaviour: >
      Compares the current run's theme frequencies with the previous run's and reports
      each theme whose frequency changed, with direction and percentage. Before a second
      run exists it reports that there is nothing to compare, rather than rendering an
      empty chart. On a WorkspaceDeleted event it removes that workspace's trend points.
    responsibilities:
      - Run-over-run comparison
      - Change direction and magnitude
    depends_on:
      - component: IssueTracking
        interaction: theme frequencies to compare
        style: sync
      - component: IdentityAccess
        interaction: workspace scope
        style: sync
      - component: FeedbackIntake
        interaction: the run a trend point is computed from
        style: sync
    dependents:
      - component: WebClient
        interaction: trend changes between runs
      - component: ReportingExport
        interaction: trends for the report
    external_dependencies:
      - name: PostgreSQL
        kind: database
        purpose: trend points per run
    entities:
      - name: TrendPoint
        identifier: trendPointId
        attributes: [themeLabel, direction, deltaPercent, computedAt]
        references:
          - entity: Theme
            owned_by: IssueTracking
            relationship: each trend point measures one theme
          - entity: ImportRun
            owned_by: FeedbackIntake
            relationship: each trend point is computed from one run

  - name: ReportingExport
    summary: Produces the PDF report, the report CSV, and the per-record export.
    behaviour: >
      Builds the six-section PDF report (summary, satisfaction, loved themes, complaints,
      recommendations, trends) and a report CSV carrying the report's own rows. Also
      produces the per-record workspace export with record id, date, text, sentiment,
      score, category, theme and source. Every satisfaction figure is labelled
      sentiment-derived inside the document. Export is owner or admin. It owns no
      deletion: workspace deletion is IdentityAccess's, and this component removes its
      own reports when it receives the WorkspaceDeleted event.
    responsibilities:
      - PDF report composition
      - Report CSV and per-record CSV as distinct documents
      - Export permission check
    depends_on:
      - component: IssueTracking
        interaction: themes for the report
        style: sync
      - component: RecommendationEngine
        interaction: recommendations for the report
        style: sync
      - component: TrendAnalysis
        interaction: trends for the report
        style: sync
      - component: IdentityAccess
        interaction: role check and workspace scope
        style: sync
    dependents:
      - component: WebClient
        interaction: PDF and CSV downloads
    external_dependencies:
      - name: PostgreSQL
        kind: database
        purpose: report metadata and record data
    entities:
      - name: Report
        identifier: reportId
        attributes: [format, generatedAt, runId]
        references:
          - entity: Workspace
            owned_by: IdentityAccess
            relationship: each report belongs to one workspace
          - entity: ImportRun
            owned_by: FeedbackIntake
            relationship: each report reflects one completed run
```

## Component Diagram

```mermaid
flowchart LR
    WC["WebClient"] --> IA["IdentityAccess"]
    WC --> FI["FeedbackIntake"]
    WC --> IT["IssueTracking"]
    WC --> RE["RecommendationEngine"]
    WC --> TA["TrendAnalysis"]
    WC --> RX["ReportingExport"]
    FI --> IA
    FI --> TX["TextAnalysis"]
    IT --> IA
    IT --> TX
    IT --> FI
    RE --> IT
    RE --> IA
    TA --> IT
    TA --> IA
    TA --> FI
    RX --> IT
    RX --> RE
    RX --> TA
    RX --> IA
```

Text fallback: the WebClient calls every other component. IdentityAccess is the root every component scopes through. FeedbackIntake calls TextAnalysis to analyse each accepted record. IssueTracking reads TextAnalysis results and feeds RecommendationEngine, TrendAnalysis and ReportingExport. There are no cycles.

## Component Summary

| Component | Purpose | Depends On | Dependents | Entities Owned |
|---|---|---|---|---|
| WebClient | Renders every screen | IdentityAccess, FeedbackIntake, IssueTracking, RecommendationEngine, TrendAnalysis, ReportingExport | — | — |
| IdentityAccess | Auth, workspaces, roles, deletion | — | WebClient, FeedbackIntake, IssueTracking, RecommendationEngine, TrendAnalysis, ReportingExport | User, Workspace, Membership |
| FeedbackIntake | Folder runs and public submissions | IdentityAccess, TextAnalysis | WebClient, IssueTracking, TrendAnalysis | FeedbackRecord, ImportRun |
| TextAnalysis | Masking and the model call | — | FeedbackIntake, IssueTracking | AnalysisResult |
| IssueTracking | Themes, ranking, both views, metrics | IdentityAccess, TextAnalysis, FeedbackIntake | WebClient, RecommendationEngine, TrendAnalysis, ReportingExport | Theme, ThemeMention |
| RecommendationEngine | One action per theme | IssueTracking, IdentityAccess | WebClient, ReportingExport | Recommendation |
| TrendAnalysis | Run-over-run change | IssueTracking, IdentityAccess, FeedbackIntake | WebClient, ReportingExport | TrendPoint |
| ReportingExport | PDF, report CSV, records export | IssueTracking, RecommendationEngine, TrendAnalysis, IdentityAccess | WebClient | Report |

## Entity Ownership

| Entity | Owning Component | Identifier | Attributes | References |
|---|---|---|---|---|
| User | IdentityAccess | userId | email, displayName, createdAt | — |
| Workspace | IdentityAccess | workspaceId | name, ownerUserId, createdAt | User |
| Membership | IdentityAccess | membershipId | role, invitedAt, joinedAt | Workspace, User |
| FeedbackRecord | FeedbackIntake | feedbackId | text, submittedAt, rating, customerName, submitterName, submitterEmail, submitterAddress, source, dedupeKey | Workspace |
| ImportRun | FeedbackIntake | runId | startedAt, finishedAt, filesRead, rowsImported, rowsSkipped, duplicatesSkipped, outcome | Workspace |
| AnalysisResult | TextAnalysis | analysisId | feedbackId, sentiment, sentimentScore, category, provider, analysedAt | — (feedbackId is an opaque key to FeedbackIntake) |
| Theme | IssueTracking | themeId | title, category, polarity, mentionCount, firstSeenAt, lastSeenAt | Workspace |
| ThemeMention | IssueTracking | mentionId | feedbackId, polarity, weight | Theme, FeedbackRecord |
| Recommendation | RecommendationEngine | recommendationId | action, evidence, status, createdAt | Theme |
| TrendPoint | TrendAnalysis | trendPointId | themeLabel, direction, deltaPercent, computedAt | Theme, ImportRun |
| Report | ReportingExport | reportId | format, generatedAt, runId | Workspace, ImportRun |

## External Dependencies

| Component | Dependency | Kind | Purpose |
|---|---|---|---|
| IdentityAccess | Supabase Auth | third-party-api | credential storage and tokens |
| IdentityAccess | PostgreSQL | database | users, workspaces, memberships |
| FeedbackIntake | PostgreSQL | database | records and runs |
| IssueTracking | PostgreSQL | database | themes |
| RecommendationEngine | PostgreSQL | database | recommendations |
| TrendAnalysis | PostgreSQL | database | trend points |
| ReportingExport | PostgreSQL | database | reports and record data |
| TextAnalysis | OpenAI-compatible model API | third-party-api | sentiment and category |
| TextAnalysis | PostgreSQL | database | analysis results |

## Rationale

| Component | Why it is a separate building block | Alternatives rejected |
|---|---|---|
| WebClient | Distinct concern (presentation) and distinct change rate (every screen) | Folding it into each backend component would duplicate rendering logic |
| IdentityAccess | Owns the tenant boundary every other component depends on; changes only when roles change | Spreading auth across components duplicates the check and leaks scope |
| FeedbackIntake | Owns the ingestion lifecycle and its error reporting; changes when file formats change | Merging with TextAnalysis would couple parsing to the provider |
| TextAnalysis | The only egress path; changes when masking or the provider changes | Embedding the call in ingestion would make masking optional |
| IssueTracking | Owns theme identity and ranking; the product's core value | Leaving grouping in ingestion made the scan's pipeline monolithic |
| RecommendationEngine | Owns the playbook, which changes with business advice, not with data | Merging with IssueTracking would couple advice to grouping |
| TrendAnalysis | Owns run-over-run comparison, a different lifecycle from current-state ranking | Computing trends in the dashboard duplicated logic across views |
| ReportingExport | Owns document composition, which changes with the report design | Splitting PDF and CSV into two components duplicated the read model |

## Component-boundary options considered

The person chose to follow the existing module boundaries (Q1 A).

- **Option A — follow existing module boundaries:** pros: minimal rework, the scan already documents each boundary, the team knows them; cons: keeps the ingestion module doing both parsing and analysis composition; reversibility: high.
- **Option B — four coarse components:** pros: fewer moving parts; cons: a single page change touches every concern, and the existing code would be reorganised for no product gain; reversibility: medium.
- **Option C — feature-sliced:** pros: maps one-to-one to screens; cons: duplicates the analysis path between dashboard and reports; reversibility: medium.
- **Recommendation:** A, because the code already implements these boundaries and the deadline does not fund a reorganisation.
