# Notebook: 03_Silver_to_Gold_Scorecard
# Purpose:  Read silver_student_kpi_snapshot, assign experiment variants,
#           aggregate KPIs, write gold_experiment_scorecard.
# Lakehouse: SIP_Lakehouse (must be attached before running)
# Pipeline:  Step 2 of 2 in SIP_Orchestration_Pipeline
#            Only runs after 02_Bronze_to_Silver_Transform succeeds.

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, when, avg, count, current_timestamp, lit,
    round as spark_round
)
from pyspark.sql.functions import sum as spark_sum

spark = SparkSession.builder.getOrCreate()

# ── CELL 1: READ SILVER ──────────────────────────────────────────────────────
print("Reading silver_student_kpi_snapshot...")
silver = spark.table("silver_student_kpi_snapshot")
print(f"  Row count: {silver.count()}")

# ── CELL 2: ASSIGN EXPERIMENT VARIANTS ──────────────────────────────────────
# In production, variant assignment comes from an experiment metadata table.
# Here we assign deterministically by student_id modulo 3 to ensure
# reproducible, balanced splits across pipeline runs.

silver_with_variant = silver.withColumn(
    "experiment_variant",
    when(col("student_id") % 3 == 0, lit("control"))
    .when(col("student_id") % 3 == 1, lit("variant_a"))
    .otherwise(lit("variant_b"))
)

print("Variant distribution:")
silver_with_variant.groupBy("experiment_variant").count().show()

# ── CELL 3: AGGREGATE TO GOLD SCORECARD ─────────────────────────────────────
# One row per experiment variant.
# All KPI metrics defined canonically in DATA_DICTIONARY.md.

print("Building Gold experiment scorecard...")

gold = (silver_with_variant
    .groupBy("experiment_variant")
    .agg(
        count("student_id").alias("sample_size"),
        spark_round(avg("engagement_score"), 2).alias("avg_engagement_score"),
        spark_round(avg("attendance_pct"), 2).alias("avg_attendance_pct"),
        spark_round(avg("avg_hw_score"), 2).alias("avg_hw_score"),
        spark_sum(when(col("risk_level") == "critical", 1).otherwise(0)).alias("critical_risk_count"),
        spark_sum(when(col("risk_level") == "high", 1).otherwise(0)).alias("high_risk_count"),
        spark_sum(when(col("risk_level") == "low", 1).otherwise(0)).alias("low_risk_count"),
        current_timestamp().alias("scorecard_date")
    )
    .withColumn("experiment_id", lit("EXP_2024_Q2_ENGAGEMENT"))
)

print("Gold scorecard:")
display(gold)

# ── CELL 4: WRITE GOLD DELTA TABLE ──────────────────────────────────────────
(gold.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("gold_experiment_scorecard"))

count = spark.table("gold_experiment_scorecard").count()
print(f"✓ Gold table written — {count} rows (one per variant)")
print("✓ Silver → Gold transformation complete")

# ── CELL 5: PIPELINE SUMMARY ─────────────────────────────────────────────────
print("\n── Full pipeline summary ──")
for t, label in [
    ("bronze_students_raw",        "Bronze  students_raw"),
    ("silver_student_kpi_snapshot","Silver  kpi_snapshot"),
    ("gold_experiment_scorecard",  "Gold    scorecard   "),
]:
    print(f"  {label}: {spark.table(t).count()} rows")
