"""Unit tests for the ingestion config (config/tables.yml and config_utils)."""
from pathlib import Path

import pytest

from config_utils import build_rows, load_feeds, validate_feed

TABLES_YML = Path(__file__).resolve().parents[1] / "config" / "tables.yml"


def valid_feed(**overrides):
    feed = {
        "name": "orders",
        "source_path": "/Volumes/{catalog}/bronze/landing/orders",
        "format": "json",
        "target_table": "orders_raw",
        "load_type": "append",
        "keys": ["order_id", "line_no"],
    }
    feed.update(overrides)
    return feed


def test_tables_yml_builds_four_feeds():
    rows = build_rows(load_feeds(TABLES_YML), "manufacturing_dev")
    assert [r[0] for r in rows] == ["customers", "products", "orders", "returns"]


@pytest.mark.parametrize("catalog", ["manufacturing_dev", "manufacturing_qa", "manufacturing_prod"])
def test_catalog_placeholder_resolves_for_every_environment(catalog):
    for row in build_rows(load_feeds(TABLES_YML), catalog):
        source_path = row[1]
        assert source_path.startswith(f"/Volumes/{catalog}/bronze/landing/")
        assert "{catalog}" not in source_path


def test_cdc_feeds_in_tables_yml_have_sequence_by():
    for feed in load_feeds(TABLES_YML):
        if feed["load_type"] in {"scd1", "scd2"}:
            assert feed.get("sequence_by")


def test_is_active_defaults_to_true():
    rows = build_rows([valid_feed()], "manufacturing_dev")
    assert rows[0][7] is True


@pytest.mark.parametrize("bad_field, bad_value, message", [
    ("load_type", "upsert", "invalid load_type"),
    ("format", "parquet", "unsupported format"),
    ("keys", [], "at least one key"),
    ("source_path", "/Volumes/manufacturing_dev/bronze/landing/orders", "{catalog} placeholder"),
])
def test_invalid_feed_is_rejected(bad_field, bad_value, message):
    with pytest.raises(ValueError, match=message):
        validate_feed(valid_feed(**{bad_field: bad_value}))


def test_missing_key_is_rejected():
    feed = valid_feed()
    del feed["target_table"]
    with pytest.raises(ValueError, match="missing keys"):
        validate_feed(feed)


def test_scd_feed_without_sequence_by_is_rejected():
    with pytest.raises(ValueError, match="no sequence_by"):
        validate_feed(valid_feed(load_type="scd2", keys=["customer_id"]))


def test_duplicate_feed_names_are_rejected():
    with pytest.raises(ValueError, match="Duplicate feed names"):
        build_rows([valid_feed(), valid_feed()], "manufacturing_dev")