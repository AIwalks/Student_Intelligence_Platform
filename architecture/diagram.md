# Architecture — Student Intelligence Platform

## Layer Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│  Microsoft Fabric — Student_Intelligence_Platform workspace         │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  SIP_Lakehouse (OneLake + Delta)                            │   │
│  │                                                             │   │
│  │  Files/                    Tables/                         │   │
│  │  ├── bronze/               ├── bronze_students_raw         │   │
│  │  │   ├── students_raw.csv  ├── bronze_trigger_rules_raw    │   │
│  │  │   └── trigger_rules.csv ├── silver_student_kpi_snapshot │   │
│  │  ├── silver/               ├── silver_ai_interpretations   │   │
│  │  │   ├── kpi_snapshot.csv  └── gold_experiment_scorecard   │   │
│  │  │   └── ai_interp.csv                                     │   │
│  │  └── gold/                                                  │   │
│  │      └── scorecard.csv                                     │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                              ↑                                      │
│          ┌───────────────────┼───────────────────┐                 │
│          │                                       │                 │
│  ┌───────────────┐                    ┌──────────────────────┐     │
│  │  Notebooks    │                    │  SIP_Orchestration   │     │
│  │               │                    │  Pipeline            │     │
│  │  01_Load      │                    │                      │     │
│  │  02_B→S  ─────┼────────────────────► Bronze_to_Silver     │     │
│  │  03_S→G  ─────┼────────────────────►   │(on success)      │     │
│  │               │                    │   ▼                  │     │
│  └───────────────┘                    │ Silver_to_Gold       │     │
│                                       └──────────────────────┘     │
│                              ↑                                      │
│                    ┌─────────────────────┐                         │
│                    │ Student_Intelligence│                         │
│                    │ _Agent              │                         │
│                    │                     │                         │
│                    │ Grounded in:        │                         │
│                    │ • silver_kpi        │                         │
│                    │ • silver_ai_interp  │                         │
│                    │ • gold_scorecard    │                         │
│                    │                     │                         │
│                    │ Governance rule:    │                         │
│                    │ Flags pending AI    │                         │
│                    │ review on all       │                         │
│                    │ interpretations     │                         │
│                    └─────────────────────┘                         │
└─────────────────────────────────────────────────────────────────────┘
```

## Data Flow

```
Source Systems (SQL Server)
        │
        ▼
Bronze Layer — Raw, append-only, never modified
        │
        ▼ (02_Bronze_to_Silver_Transform.py)
        │  • Null checks on UserID, AttendancePct, AvgHWScore
        │  • Compute submission_rate_pct
        │  • Compute engagement_score (weighted composite)
        │  • Classify risk_level (critical/high/medium/low)
        │
        ▼
Silver Layer — Cleaned, conformed, analysis-ready
        │
        ▼ (03_Silver_to_Gold_Scorecard.py)
        │  • Assign experiment variants
        │  • Aggregate KPIs by variant
        │  • Compute risk counts per variant
        │
        ▼
Gold Layer — Experiment scorecards, BI-ready
        │
        ▼
Student_Intelligence_Agent
        │  • NL query → SQL → Delta table → response
        │  • Governance: surfaces pending review status
        │
        ▼
Stakeholders / Experimentation Team
```

## Governance Contract

AI interpretations in `silver_ai_interpretations`:
- Land with `review_status = pending`
- Agent surfaces pending status in responses
- No automated action fires until `review_status = approved`

This matches the Sentinel pipeline governance model in Colaberry_AI.
