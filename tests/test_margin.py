"""Unit tests for gold margin calculations (pipelines/transforms/margin.py)."""
import pytest

from transforms.margin import add_margin_columns

COLUMNS = ["product_id", "gross_revenue", "returns_value", "cogs"]


def run(spark, rows):
    df = spark.createDataFrame(rows, COLUMNS)
    return {r["product_id"]: r for r in add_margin_columns(df).collect()}


def test_standard_margin(spark):
    r = run(spark, [("P1", 100.0, 10.0, 60.0)])["P1"]
    assert r["net_revenue"] == pytest.approx(90.0)
    assert r["gross_margin"] == pytest.approx(30.0)
    assert r["margin_pct"] == pytest.approx(0.3333)


def test_negative_margin_when_cost_exceeds_revenue(spark):
    r = run(spark, [("P1", 100.0, 0.0, 120.0)])["P1"]
    assert r["gross_margin"] == pytest.approx(-20.0)
    assert r["margin_pct"] == pytest.approx(-0.2)


def test_margin_pct_is_null_when_everything_is_returned(spark):
    r = run(spark, [("P1", 50.0, 50.0, 20.0)])["P1"]
    assert r["net_revenue"] == pytest.approx(0.0)
    assert r["gross_margin"] == pytest.approx(-20.0)
    assert r["margin_pct"] is None


def test_margin_pct_is_null_for_zero_revenue(spark):
    r = run(spark, [("P1", 0.0, 0.0, 0.0)])["P1"]
    assert r["margin_pct"] is None


def test_rows_are_calculated_independently(spark):
    result = run(spark, [("P1", 100.0, 10.0, 60.0), ("P2", 200.0, 0.0, 150.0)])
    assert result["P1"]["margin_pct"] == pytest.approx(0.3333)
    assert result["P2"]["margin_pct"] == pytest.approx(0.25)