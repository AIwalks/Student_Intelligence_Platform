# Architecture Decision Record — Microsoft Fabric Implementation

**Project:** Student Intelligence Platform  
**Date:** June 2026  
**Status:** Implemented

---

## Decision 1: Medallion Architecture (Bronze/Silver/Gold)

**Context:** Need a scalable, auditable data layer that supports both deterministic pipeline outputs and AI-generated interpretations.

**Decision:** Implement three-layer Delta lakehouse in Microsoft Fabric OneLake.

**Rationale:**
- Bronze preserves raw source data — enables full reprocessing if logic changes
- Silver is the single source of truth for AI grounding — cleaned, conformed, no ambiguity
- Gold is optimized for consumption — stakeholders and reports never touch Silver directly
- Delta format provides ACID transactions, schema enforcement, and time travel

**Consequences:** All AI Data Agent queries are grounded in Silver/Gold only. Bronze is never exposed to downstream consumers.

---

## Decision 2: PySpark for Transformations

**Context:** Transformation logic exists in Python/SQLAlchemy in the FastAPI stack.

**Decision:** Re-implement Bronze → Silver transformations as PySpark notebooks in Fabric.

**Rationale:**
- Native to Fabric compute — no external dependencies
- Identical business logic to the Python services (same engagement_score formula, same risk classification thresholds)
- Spark's lazy evaluation means the DAG is optimized before execution
- `overwriteSchema = true` allows safe schema evolution without migration scripts

**Metric parity:** `engagement_score` and `risk_level` produce identical results in both the FastAPI Python service and the Fabric PySpark notebook — same formula, same thresholds.

---

## Decision 3: Fabric Data Agent for Self-Serve Q&A

**Context:** Experimentation teams need self-serve access to student risk data without writing SQL.

**Decision:** Deploy a Fabric Data Agent grounded in Silver and Gold Delta tables.

**Rationale:**
- Same governed pattern as the Sentinel AI pipeline — agent answers questions, humans validate
- Grounding in Silver/Gold only ensures answers are based on cleaned, conformed data
- Agent instructions enforce governance language — responses flag `pending` review status
- No hallucination risk on numerical outputs — agent generates and executes SQL against Delta tables

**Governance rule carried forward:** Agent instructions include: *"Flag that AI interpretations require human approval before any action is taken."*

---

## Decision 4: Pipeline Orchestration with Success Dependency

**Context:** Bronze → Silver and Silver → Gold must run in strict sequence.

**Decision:** Fabric Data Pipeline with `Bronze_to_Silver` → (on success) → `Silver_to_Gold` dependency.

**Rationale:**
- Hard dependency prevents Gold from being built on stale Silver data
- Pipeline run history provides full audit trail with timestamps and durations
- Failure in Bronze_to_Silver surfaces immediately — Gold is never partially updated
- Mirrors the `trigger_processing_service` → `sentinel_orchestration_service` dependency chain in the Python stack

---

## Metric Definitions (Canonical)

These definitions are the single source of truth. All downstream consumers (Power BI, Data Agent, scorecards) must use these exact formulas.

```
submission_rate_pct = (NoOfAssignmentsSubmitted / TotalNoOfAssignments) × 100
                      → 0.0 if TotalNoOfAssignments = 0

engagement_score    = (Past10DaysLogon / 10 × 30)
                    + (AttendancePercentage / 100 × 40)
                    + (submission_rate_pct / 100 × 30)

risk_level          = critical  if engagement_score < 30
                    = high      if engagement_score < 50
                    = medium    if engagement_score < 70
                    = low       if engagement_score >= 70
```

---

## Validation Checklist (Pre-Launch)

- [ ] Bronze row count matches source system count
- [ ] Silver `student_id` has zero nulls
- [ ] Silver `engagement_score` range is 0–100 for all rows
- [ ] Gold variant sample sizes sum to total Silver row count
- [ ] Data Agent returns correct risk count (matches Silver groupBy query)
- [ ] Pipeline dependency fires correctly — Silver_to_Gold does not run on Bronze failure
- [ ] AI interpretation `review_status` defaults to `pending` on insert
