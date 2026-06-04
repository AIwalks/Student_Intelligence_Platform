# Notebook: 02_Bronze_to_Silver_Transform
# Purpose:  Read bronze_students_raw, run data quality checks,
#           compute engagement_score + risk_level, write silver_student_kpi_snapshot.
# Lakehouse: SIP_Lakehouse (must be attached before running)
# Pipeline:  Step 1 of 2 in SIP_Orchestration_Pipeline

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, when, round as spark_round, current_timestamp, lit
)

spark = SparkSession.builder.getOrCreate()

# ── CELL 1: READ BRONZE ──────────────────────────────────────────────────────
print("Reading bronze_students_raw...")
bronze = spark.table("bronze_students_raw")
print(f"  Row count: {bronze.count()}")
bronze.printSchema()

# ── CELL 2: DATA QUALITY CHECKS ─────────────────────────────────────────────
print("\nRunning data quality checks...")

total              = bronze.count()
nulls_userid       = bronze.filter(col("UserID").isNull()).count()
nulls_attendance   = bronze.filter(col("AttendancePercentage").isNull()).count()
nulls_hwscore      = bronze.filter(col("AvgHWScore").isNull()).count()

print(f"  Total rows:           {total}")
print(f"  Null UserIDs:         {nulls_userid}  {'✓' if nulls_userid == 0 else '✗ FAIL'}")
print(f"  Null AttendancePct:   {nulls_attendance}")
print(f"  Null AvgHWScore:      {nulls_hwscore}")

# Drop rows with no UserID — cannot process without a primary key
bronze_clean = bronze.filter(col("UserID").isNotNull())
print(f"\n  Rows after cleaning:  {bronze_clean.count()}")
print("✓ Quality checks complete")

# ── CELL 3: TRANSFORM BRONZE → SILVER ───────────────────────────────────────
# Metric definitions (canonical — must match DATA_DICTIONARY.md):
#
#   submission_rate_pct = (NoOfAssignmentsSubmitted / TotalNoOfAssignments) × 100
#
#   engagement_score    = (Past10DaysLogon / 10 × 30)
#                       + (AttendancePercentage / 100 × 40)
#                       + (submission_rate_pct / 100 × 30)
#
#   risk_level          = critical (<30) | high (<50) | medium (<70) | low (≥70)

print("\nTransforming Bronze → Silver...")

silver = (bronze_clean
    .withColumn(
        "submission_rate_pct",
        spark_round(
            when(col("TotalNoOfAssignments") > 0,
                 col("NoOfAssignmentsSubmitted") / col("TotalNoOfAssignments") * 100
            ).otherwise(lit(0.0)), 1)
    )
    .withColumn(
        "engagement_score",
        spark_round(
            (col("Past10DaysLogon") / 10 * 30) +
            (col("AttendancePercentage") / 100 * 40) +
            (col("submission_rate_pct") / 100 * 30), 1)
    )
    .withColumn(
        "risk_level",
        when(col("engagement_score") < 30, lit("critical"))
        .when(col("engagement_score") < 50, lit("high"))
        .when(col("engagement_score") < 70, lit("medium"))
        .otherwise(lit("low"))
    )
    .withColumn("snapshot_date", current_timestamp())
    .select(
        col("UserID").alias("student_id"),
        col("ActiveStatus").alias("active_status"),
        col("AttendancePercentage").alias("attendance_pct"),
        col("AvgHWScore").alias("avg_hw_score"),
        col("HWsBehind").alias("hws_behind"),
        col("LastLoginDays").alias("last_login_days"),
        col("Past10DaysLogon").alias("past10_logons"),
        col("submission_rate_pct"),
        col("engagement_score"),
        col("risk_level"),
        col("PaymentBalance").alias("payment_balance"),
        col("snapshot_date")
    )
)

print(f"  Output rows: {silver.count()}")
print("\nRisk distribution:")
silver.groupBy("risk_level").count().orderBy("risk_level").show()

# ── CELL 4: WRITE SILVER DELTA TABLE ────────────────────────────────────────
print("Writing silver_student_kpi_snapshot...")

(silver.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable("silver_student_kpi_snapshot"))

count = spark.table("silver_student_kpi_snapshot").count()
print(f"✓ Silver table written — {count} rows")
print("✓ Bronze → Silver transformation complete")
