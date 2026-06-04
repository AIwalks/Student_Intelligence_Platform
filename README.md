# Student Intelligence Platform

> AI-powered student engagement intelligence built on **Microsoft Fabric** — Bronze/Silver/Gold lakehouse, PySpark transformations, governed AI Data Agent, and orchestrated pipeline.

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
│  trigger_rules   →     ai_interpret         scorecard   │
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
                   Governed: flags pending AI review
```

---

## What's Built

| Component | Technology | Maps to JD |
|---|---|---|
| Bronze/Silver/Gold lakehouse | Microsoft Fabric OneLake + Delta | Req 1, 2 |
| Bronze → Silver PySpark transform | Fabric Notebook | Req 4 |
| Data quality checks | PySpark null/schema validation | Req 5 |
| Silver → Gold scorecard aggregation | Fabric Notebook | Req 3, 6 |
| Orchestration pipeline | Fabric Data Pipeline | Req 4 |
| AI Data Agent | Fabric Data Agent | Req 7 |
| Data dictionary + ADRs | `/docs` folder | Req 8 |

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

This mirrors the governed AI pattern in [Colaberry_AI](https://github.com/AIwalks/Colaberry_AI) — the Sentinel pipeline's Material Change Gate and Governance Review Queue.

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
└── architecture/
    └── diagram.md                          # Architecture diagram + layer descriptions
```

---

## Stack

- **Microsoft Fabric** — Lakehouse, Notebooks, Data Pipeline, Data Agent
- **PySpark** — Bronze → Silver → Gold transformations
- **Delta Lake** — ACID transactions, schema enforcement, time travel
- **Anthropic Claude** — AI risk interpretation (via Fabric Data Agent)
- **Python** — Seed data generation, pipeline logic

---

## Related

- [Colaberry_AI](https://github.com/AIwalks/Colaberry_AI) — Python/FastAPI implementation of the same architecture with the full Sentinel intelligence pipeline
