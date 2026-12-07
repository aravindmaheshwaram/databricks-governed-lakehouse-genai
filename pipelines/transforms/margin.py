"""
Margin calculations for the gold layer.
Used by pipelines/gold/build_gold.py and covered by tests/test_margin.py.
"""
from pyspark.sql import functions as F


def add_margin_columns(df):
    """
    Add net_revenue, gross_margin and margin_pct to a DataFrame that has
    gross_revenue, returns_value and cogs.

    margin_pct is NULL when net_revenue is zero or negative, to avoid
    division by zero and misleading percentages.
    """
    return (df
        .withColumn("net_revenue", F.col("gross_revenue") - F.col("returns_value"))
        .withColumn("gross_margin", F.col("net_revenue") - F.col("cogs"))
        .withColumn("margin_pct",
                    F.when(F.col("net_revenue") > 0,
                           F.round(F.col("gross_margin") / F.col("net_revenue"), 4))))