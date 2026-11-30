# Entities — u1-walking-slice

**Stage:** Functional Design · **Unit:** U1 `u1-walking-slice` · **Date:** 2026-11-28
**Upstream:** `inception/units-generation/unit-of-work.md` (the U1 definition), `inception/domain-design/components.md`, `inception/requirements-analysis/requirements.md`, `inception/user-stories/stories.md`, `inception/contract-design/contract-summary.md`

Logical types only: this is a design model, not a schema.

```yaml
entities:
  - name: User
    description: A person who can sign in.
    attributes:
      - { name: userId, type: identifier, required: true, unique: true }
      - { name: email, type: string, required: true, unique: true }
      - { name: displayName, type: string, required: false }
      - { name: createdAt, type: timestamp, required: true }
    constraints:
      - email is unique across all users
      - email is never sent for analysis

  - name: Workspace
    description: A business's tenancy boundary.
    attributes:
      - { name: workspaceId, type: identifier, required: true, unique: true }
      - { name: name, type: string, required: true, min: 1, max: 120 }
      - { name: ownerUserId, type: identifier, required: true, references: User.userId }
      - { name: publicSlug, type: string, required: true, unique: true }
      - { name: createdAt, type: timestamp, required: true }
    constraints:
      - exactly one owner
      - deleting a workspace deletes every entity that references it
    relationships:
      - { to: User, cardinality: many-to-one, direction: workspace to owner }

  - name: Membership
    description: A user's role inside a workspace.
    attributes:
      - { name: membershipId, type: identifier, required: true, unique: true }
      - { name: workspaceId, type: identifier, required: true, references: Workspace.workspaceId }
      - { name: userId, type: identifier, required: true, references: User.userId }
      - { name: role, type: enumeration, required: true, values: [owner, admin, member] }
      - { name: invitedAt, type: timestamp, required: true }
    constraints:
      - a user appears at most once per workspace

  - name: FeedbackRecord
    description: One piece of customer feedback from a CSV or the public form.
    attributes:
      - { name: feedbackId, type: identifier, required: true, unique: true }
      - { name: workspaceId, type: identifier, required: true, references: Workspace.workspaceId }
      - { name: text, type: string, required: true, min: 1 }
      - { name: submittedAt, type: timestamp, required: true }
      - { name: rating, type: integer, required: false, min: 1, max: 5 }
      - { name: customerName, type: string, required: false }
      - { name: submitterName, type: string, required: false }
      - { name: submitterEmail, type: string, required: false }
      - { name: submitterAddress, type: string, required: false }
      - { name: source, type: enumeration, required: true, values: [csv, public] }
      - { name: sourceFile, type: string, required: false }
      - { name: sourceRow, type: integer, required: false, min: 1 }
      - { name: dedupeKey, type: string, required: true }
      - { name: dateWasMissing, type: boolean, required: true, default: false }
    constraints:
      - dedupeKey is unique per workspace, derived by BR2.4
      - sourceFile and sourceRow are required when source is csv
      - submitterEmail and submitterName are stored but never sent for analysis
      - sentiment and category are not stored here; they live on the AnalysisResult for the latest run
    relationships:
      - { to: Workspace, cardinality: many-to-one, direction: record to workspace }

  - name: ImportRun
    description: One press of Run analysis over one folder.
    attributes:
      - { name: runId, type: identifier, required: true, unique: true }
      - { name: workspaceId, type: identifier, required: true, references: Workspace.workspaceId }
      - { name: state, type: enumeration, required: true, values: [queued, reading, analysing, completed, completed_no_usable_records, failed] }
      - { name: startedAt, type: timestamp, required: true }
      - { name: finishedAt, type: timestamp, required: false }
      - { name: filesRead, type: integer, required: true, default: 0 }
      - { name: rowsImported, type: integer, required: true, default: 0 }
      - { name: rowsSkipped, type: integer, required: true, default: 0 }
      - { name: duplicatesSkipped, type: integer, required: true, default: 0 }
    constraints:
      - at most one run in state reading or analysing per workspace
    relationships:
      - { to: Workspace, cardinality: many-to-one, direction: run to workspace }

  - name: AnalysisResult
    description: What the model returned for one record, after masking.
    attributes:
      - { name: analysisId, type: identifier, required: true, unique: true }
      - { name: feedbackId, type: identifier, required: true }
      - { name: runId, type: identifier, required: true }
      - { name: sentiment, type: enumeration, required: true, values: [positive, neutral, negative] }
      - { name: sentimentScore, type: number, required: true, min: -1, max: 1 }
      - { name: category, type: enumeration, required: true, values: [Product, Pricing, Support, Delivery, Billing, Checkout, Login, Usability, Other] }
      - { name: provider, type: string, required: true }
      - { name: analysedAt, type: timestamp, required: true }
    constraints:
      - exactly one result per record per run
    relationships:
      - { to: FeedbackRecord, cardinality: many-to-one, direction: result to record }

  - name: Theme
    description: A recurring complaint or praise sharing a category and topic.
    attributes:
      - { name: themeId, type: identifier, required: true, unique: true }
      - { name: workspaceId, type: identifier, required: true, references: Workspace.workspaceId }
      - { name: title, type: string, required: true }
      - { name: category, type: enumeration, required: true, values: [Product, Pricing, Support, Delivery, Billing, Checkout, Login, Usability, Other] }
      - { name: polarity, type: enumeration, required: true, values: [loved, complained] }
      - { name: state, type: enumeration, required: true, values: [active, dormant] }
      - { name: mentionCount, type: integer, required: true, min: 0 }
      - { name: lastRunMentionCount, type: integer, required: true, min: 0 }
      - { name: firstSeenAt, type: timestamp, required: true }
      - { name: lastSeenAt, type: timestamp, required: true }
    constraints:
      - identity is stable across restarts, derived from workspace and title, never from a salted hash
    relationships:
      - { to: Workspace, cardinality: many-to-one, direction: theme to workspace }

  - name: ThemeMention
    description: The link between a theme and a record that supports it.
    attributes:
      - { name: mentionId, type: identifier, required: true, unique: true }
      - { name: themeId, type: identifier, required: true, references: Theme.themeId }
      - { name: feedbackId, type: identifier, required: true, references: FeedbackRecord.feedbackId }
      - { name: polarity, type: enumeration, required: true, values: [loved, complained] }
      - { name: weight, type: number, required: true, min: 0, max: 1 }
    constraints:
      - one mention per theme and record pair

  - name: Recommendation
    description: One action tied to one theme.
    attributes:
      - { name: recommendationId, type: identifier, required: true, unique: true }
      - { name: themeId, type: identifier, required: true, references: Theme.themeId }
      - { name: action, type: string, required: true }
      - { name: evidence, type: string, required: true }
      - { name: status, type: enumeration, required: true, values: [open, accepted, dismissed], note: "open in v1; accepted and dismissed are reserved and set by no surface yet" }
      - { name: createdAt, type: timestamp, required: true }

  - name: TrendPoint
    description: One theme's change between two runs.
    attributes:
      - { name: trendPointId, type: identifier, required: true, unique: true }
      - { name: themeId, type: identifier, required: true, references: Theme.themeId }
      - { name: runId, type: identifier, required: true, references: ImportRun.runId }
      - { name: direction, type: enumeration, required: true, values: [up, down, unchanged] }
      - { name: deltaPercent, type: number, required: true }
      - { name: computedAt, type: timestamp, required: true }
    constraints:
      - the trend label reported to consumers is Theme.title, not a stored copy
```

## Entity set

Ten entities. Identity and tenancy pivot on `Workspace`: `Membership`, `FeedbackRecord`, `ImportRun` and `Theme` carry `workspaceId` directly, `AnalysisResult` reaches the workspace through its `FeedbackRecord`, and the remaining entities reach it through `Theme`.

`FeedbackRecord` is where the CSV path and the public path meet, so deduplication, masking input and the analysis result all hang off one identity. `Theme` and `ThemeMention` are deliberately separate: without the mention link a mention count cannot be recomputed and a theme cannot open into the records behind it.

`AnalysisResult` points at `FeedbackRecord` by identifier only. That keeps the analysis component free of a dependency on the intake component, which is why the model call can never reach the database directly.
