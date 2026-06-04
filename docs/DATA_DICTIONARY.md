# Data Dictionary — Student Intelligence Platform

> Covers all Bronze, Silver, and Gold Delta tables in `SIP_Lakehouse` on Microsoft Fabric,
> and the corresponding SQLAlchemy models in the Python/FastAPI stack.

---

## Table of Contents

1. [Bronze Layer](#bronze-layer)
2. [Silver Layer](#silver-layer)
3. [Gold Layer](#gold-layer)
4. [Metric Definitions](#metric-definitions)
5. [Governance Rules](#governance-rules)
6. [Naming Conventions](#naming-conventions)

---

## Bronze Layer

Raw, unmodified data ingested from source systems. Never modified after load. Append-only where possible.

### `bronze_students_raw`

Grain: one row per student per ingestion snapshot.

| Column | Type | Nullable | Description |
|---|---|---|---|
| `UserID` | integer | No | Primary key. Unique student identifier. Join key to all downstream tables. |
| `UserName` | string | Yes | System username |
| `FirstName` | string | Yes | Student first name |
| `LastName` | string | Yes | Student last name |
| `Email` | string | Yes | Contact email |
| `PhoneNumber` | string | Yes | Contact phone (used for SMS/WhatsApp routing) |
| `ActiveStatus` | string | Yes | Enrollment status: `Active`, `At Risk`, `Inactive`, `Completed` |
| `StatusI` | string | Yes | Secondary status flag: `Y` or `N` |
| `Past10DaysLogon` | integer | Yes | Number of logins in the past 10 days. Range: 0–10. |
| `LastActivityDays` | integer | Yes | Days since last platform activity |
| `LastLoginDays` | integer | Yes | Days since last login |
| `DaysInStatus` | integer | Yes | Days student has been in current ActiveStatus |
| `HWsBehind` | integer | Yes | Number of homework assignments overdue |
| `AttendancePercentage` | double | Yes | Cumulative attendance rate. Range: 0–100. |
| `AvgHWScore` | double | Yes | Average homework score. Range: 0–100. |
| `AvgEffRating` | double | Yes | Average effort rating from instructors. Range: 1–5. |
| `NoOfAssignmentsSubmitted` | integer | Yes | Total assignments submitted to date |
| `TotalNoOfAssignments` | integer | Yes | Total assignments expected to date |
| `Total_Payments` | double | Yes | Cumulative payments made ($) |
| `PaymentBalance` | integer | Yes | Outstanding balance ($) |
| `IsClassActive` | integer | Yes | Whether student's class is currently active: 0 or 1 |

**Source:** `AI_ChatBot_TriggerData` (SQL Server production)
**Load pattern:** Full overwrite on each pipeline run

---

### `bronze_trigger_rules_raw`

Grain: one row per trigger rule definition.

| Column | Type | Nullable | Description |
|---|---|---|---|
| `CB_ID` | integer | No | Primary key. Rule identifier. |
| `TriggerType` | string | Yes | Rule category name (e.g. `trigger_attendancepercentage`) |
| `KPI` | string | Yes | KPI column name this rule evaluates (e.g. `AttendancePercentage`) |
| `Severity` | integer | Yes | Severity level: 1 (low) to 3 (critical) |
| `TriggerLow` | decimal | Yes | Lower threshold value that fires this rule |
| `TriggerHigh` | decimal | Yes | Upper threshold value that fires this rule |

**Source:** `AI_ChatBot_TriggerRules` (SQL Server production)

---

## Silver Layer

Curated, cleaned, analysis-ready data products. Conformed to agreed definitions. Deduplicated. Safe for direct use in dashboards, scorecards, and AI grounding.

### `silver_student_kpi_snapshot`

Grain: one row per student per snapshot date.

| Column | Type | Nullable | Description |
|---|---|---|---|
| `student_id` | integer | No | Foreign key to `bronze_students_raw.UserID` |
| `active_status` | string | Yes | Conformed enrollment status |
| `attendance_pct` | double | Yes | Attendance percentage (pass-through from Bronze) |
| `avg_hw_score` | double | Yes | Average HW score (pass-through from Bronze) |
| `hws_behind` | integer | Yes | Overdue homework count |
| `last_login_days` | integer | Yes | Days since last login |
| `past10_logons` | integer | Yes | Logins in last 10 days |
| `submission_rate_pct` | double | No | **Computed.** See [Metric Definitions](#metric-definitions) |
| `engagement_score` | double | No | **Computed.** See [Metric Definitions](#metric-definitions) |
| `risk_level` | string | No | **Computed.** `critical` \| `high` \| `medium` \| `low` |
| `payment_balance` | integer | Yes | Outstanding payment balance ($) |
| `snapshot_date` | timestamp | No | Pipeline run timestamp |

**Refresh SLA:** Updated on every pipeline run
**Validation rules:** `student_id` must not be null; `engagement_score` must be 0–100

---

### `silver_ai_interpretations`

Grain: one row per AI interpretation event per student.

| Column | Type | Nullable | Description |
|---|---|---|---|
| `interpretation_id` | integer | No | Primary key |
| `student_id` | integer | No | Foreign key to `silver_student_kpi_snapshot.student_id` |
| `risk_level` | string | No | AI-assigned risk level: `critical` \| `high` \| `medium` \| `low` |
| `confidence` | double | No | Model confidence score. Range: 0.0–1.0 |
| `summary` | string | No | Natural language summary of student's situation |
| `recommended_action` | string | No | AI-recommended intervention action |
| `review_status` | string | No | Governance status: `pending` \| `approved` \| `rejected` |
| `generated_at` | timestamp | No | Timestamp of AI generation |
| `is_active` | boolean | No | Whether this is the current active interpretation for this student |

**Governance rule:** Downstream automation (mentor messages, alerts) only fires on `review_status = 'approved'` records. `pending` records are surfaced in the governance review queue only.

---

## Gold Layer

Business-ready aggregated outputs. Optimized for scorecards, dashboards, and reporting. Single source of truth for experiment KPIs.

### `gold_experiment_scorecard`

Grain: one row per experiment variant per scorecard run.

| Column | Type | Nullable | Description |
|---|---|---|---|
| `experiment_id` | string | No | Experiment identifier (e.g. `EXP_2024_Q2_ENGAGEMENT`) |
| `experiment_variant` | string | No | Variant name: `control` \| `variant_a` \| `variant_b` |
| `sample_size` | integer | No | Number of students in this variant |
| `avg_engagement_score` | double | No | Mean engagement score across variant students |
| `avg_attendance_pct` | double | No | Mean attendance percentage |
| `avg_hw_score` | double | No | Mean homework score |
| `critical_risk_count` | integer | No | Count of students at critical risk level |
| `high_risk_count` | integer | No | Count of students at high risk level |
| `low_risk_count` | integer | No | Count of students at low risk level |
| `scorecard_date` | timestamp | No | Scorecard generation timestamp |

**Refresh SLA:** Updated after every Silver → Gold pipeline run
**Single source of truth:** All experiment reporting (Power BI, Data Agent, ad hoc) reads from this table only

---

## Metric Definitions

### `submission_rate_pct`
```
submission_rate_pct = (NoOfAssignmentsSubmitted / TotalNoOfAssignments) × 100

If TotalNoOfAssignments = 0, submission_rate_pct = 0.0
Range: 0–100
```

### `engagement_score`
Weighted composite of three behavioral KPIs:
```
engagement_score = (Past10DaysLogon / 10 × 30)
                 + (AttendancePercentage / 100 × 40)
                 + (submission_rate_pct / 100 × 30)

Weight rationale:
  - Attendance (40%): strongest leading indicator of completion
  - Submission rate (30%): measures active engagement with coursework
  - Login activity (30%): measures platform presence
  
Range: 0–100
```

### `risk_level`
```
critical  →  engagement_score < 30
high      →  engagement_score < 50
medium    →  engagement_score < 70
low       →  engagement_score >= 70
```

---

## Governance Rules

1. **AI outputs never fire automation directly.** Every Claude API response lands in `silver_ai_interpretations` with `review_status = 'pending'`.
2. **Human approval required.** A reviewer must set `review_status = 'approved'` before any downstream action (mentor message, alert, task creation) fires.
3. **Material change gate.** The Sentinel pipeline compares current student fingerprint against the last AI interpretation. If the student's state has not materially changed, the cached interpretation is reused — no new API call is made.
4. **Shadow mode.** The Sentinel pipeline writes only to designated tables and sends zero outbound messages until explicitly enabled.

---

## Naming Conventions

| Pattern | Example | Rule |
|---|---|---|
| Table prefix | `bronze_`, `silver_`, `gold_` | All Delta tables prefixed by layer |
| Snake case | `engagement_score` | All column names lowercase snake_case |
| Computed columns | documented in this file | All non-pass-through columns defined in Metric Definitions |
| Surrogate keys | `interpretation_id` | Auto-increment integers for write tables |
| Foreign keys | `student_id` | Named `{entity}_id` matching source primary key |
