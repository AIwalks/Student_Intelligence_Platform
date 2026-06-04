# Notebook: 01_Bronze_Silver_Gold_Load
# Purpose:  Load seed CSVs from Files/bronze, Files/silver, Files/gold
#           into Delta tables in SIP_Lakehouse.
# Run:      Once on initial setup, or to reset all tables.
# Lakehouse: SIP_Lakehouse (must be attached before running)

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

# ── BRONZE ──────────────────────────────────────────────────────────────────

bronze_students = (spark.read
    .option("header", True)
    .option("inferSchema", True)
    .csv("Files/bronze/students_raw.csv"))

bronze_students.write.format("delta").mode("overwrite") \
    .saveAsTable("bronze_students_raw")

bronze_rules = (spark.read
    .option("header", True)
    .option("inferSchema", True)
    .csv("Files/bronze/trigger_rules_raw.csv"))

bronze_rules.write.format("delta").mode("overwrite") \
    .saveAsTable("bronze_trigger_rules_raw")

print("✓ Bronze tables loaded")

# ── SILVER ──────────────────────────────────────────────────────────────────

silver_kpi = (spark.read
    .option("header", True)
    .option("inferSchema", True)
    .csv("Files/silver/student_kpi_snapshot.csv"))

silver_kpi.write.format("delta").mode("overwrite") \
    .saveAsTable("silver_student_kpi_snapshot")

silver_ai = (spark.read
    .option("header", True)
    .option("inferSchema", True)
    .csv("Files/silver/ai_interpretations.csv"))

silver_ai.write.format("delta").mode("overwrite") \
    .saveAsTable("silver_ai_interpretations")

print("✓ Silver tables loaded")

# ── GOLD ────────────────────────────────────────────────────────────────────

gold_scorecard = (spark.read
    .option("header", True)
    .option("inferSchema", True)
    .csv("Files/gold/experiment_scorecard.csv"))

gold_scorecard.write.format("delta").mode("overwrite") \
    .saveAsTable("gold_experiment_scorecard")

print("✓ Gold tables loaded")

# ── VERIFY ──────────────────────────────────────────────────────────────────

print("\n── Table row counts ──")
for t in ["bronze_students_raw", "bronze_trigger_rules_raw",
          "silver_student_kpi_snapshot", "silver_ai_interpretations",
          "gold_experiment_scorecard"]:
    print(f"  {t}: {spark.table(t).count()} rows")
