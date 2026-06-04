# Student Intelligence Platform

AI-powered student engagement intelligence built on **Microsoft Fabric** — Bronze/Silver/Gold lakehouse, PySpark transformations, governed AI Data Agent, and orchestrated pipeline.

Companion implementation to [Colaberry_AI](https://github.com/AIwalks/Colaberry_AI), demonstrating the same **Agent-First, Deterministic-Execution** architecture on the Microsoft Fabric stack.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    SIP_Lakehouse                        │
│                                                         │
│  Bronze                Silver               Gold        │
│  ──────                ──────               ────        │
│  students_raw    →     kpi_snapshot   →     experiment  │
│  trigger_rules         ai_interpret         scorecard   │
│                                                         │
│  Raw source data       Cleaned + computed   Aggregated  │
│  Never modified        Analysis-ready       Scorecards  │
└─────────────────────────────────────────────────────────┘
         ↑                    ↑                    ↑
    PySpark load         PySpark transform    PySpark agg
    (notebook 01)        (notebook 02)        (notebook 03)
         └──────────────────────────────────────────┘
                    SIP_Orchestration_Pipeline
                    Bronze_to_Silver ──► Silver_to_Gold

                              ↓
                   Student_Intelligence_Agent
                   NL queries over Silver + Gold
                   Governance: flags pending AI review
```

---

## Screenshots

### Lakehouse — Bronze / Silver / Gold Delta tables
![Lakehouse tables](screenshots/01_lakehouse_tables.png)

### Orchestration Pipeline — Bronze → Silver → Gold (both succeeded)
![Pipeline run](screenshots/02_orchestration_pipeline.png)

### Gold Experiment Scorecard — control vs variant_a vs variant_b
![Gold scorecard](screenshots/04_gold_scorecard.png)

### AI Data Agent — natural language queries over Silver + Gold tables
![Data agent](screenshots/03_data_agent.png)

---

## What's Built

| Component | Technology |
|---|---|
| Bronze/Silver/Gold lakehouse | Microsoft Fabric OneLake + Delta Lake |
| Bronze → Silver transformation | PySpark notebook with data quality checks |
| Silver → Gold scorecard | PySpark aggregation by experiment variant |
| Orchestration pipeline | Fabric Data Pipeline with success dependency |
| AI Data Agent | Fabric Data Agent grounded in Silver + Gold |
| Documentation | Data dictionary, architecture decisions, agent instructions |

---

## Key Metrics

### Engagement Score
```
engagement_score = (Past10DaysLogon / 10 × 30)
                 + (AttendancePercentage / 100 × 40)
                 + (SubmissionRate / 100 × 30)
```

### Risk Classification
```
critical  →  score < 30
high      →  score < 50
medium    →  score < 70
low       →  score ≥ 70
```

---

## Governance Model

Every AI interpretation lands in `silver_ai_interpretations` with `review_status = pending`.
**No downstream automation fires until a human approves the record.**

This mirrors the governed AI pattern in [Colaberry_AI](https://github.com/AIwalks/Colaberry_AI).

---

## Repo Structure

```
├── notebooks/
│   ├── 01_Bronze_Silver_Gold_Load.py       # Initial CSV → Delta table load
│   ├── 02_Bronze_to_Silver_Transform.py    # Bronze → Silver with DQ checks
│   └── 03_Silver_to_Gold_Scorecard.py      # Silver → Gold experiment scorecard
├── pipeline/
│   └── SIP_Orchestration_Pipeline.json     # Pipeline definition
├── data/
│   ├── bronze/                             # Seed CSVs for bronze layer
│   ├── silver/                             # Seed CSVs for silver layer
│   └── gold/                              # Seed CSVs for gold layer
├── docs/
│   ├── DATA_DICTIONARY.md                  # All tables, columns, metric definitions
│   ├── FABRIC_ARCHITECTURE.md              # Architecture decision records
│   └── AGENT_INSTRUCTIONS.md              # Data Agent system prompt + scope
├── screenshots/                            # Live Fabric workspace screenshots
└── architecture/
    └── diagram.md                          # Architecture diagram + layer descriptions
```

---

## Stack

- **Microsoft Fabric** — Lakehouse, Notebooks, Data Pipeline, Data Agent
- **PySpark** — Bronze → Silver → Gold transformations
- **Delta Lake** — ACID transactions, schema enforcement, time travel
- **Python** — Seed data generation, pipeline logic

---

## Related

- [Colaberry_AI](https://github.com/AIwalks/Colaberry_AI) — Python/FastAPI implementation of the same architecture with the full Sentinel intelligence pipeline
