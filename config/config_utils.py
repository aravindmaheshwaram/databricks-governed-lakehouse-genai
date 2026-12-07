"""
Helpers for the metadata-driven ingestion config (config/tables.yml).
Used by config/load_config and covered by tests/test_config.py.
"""
import yaml

REQUIRED_KEYS = {"name", "source_path", "format", "target_table", "load_type", "keys"}
VALID_FORMATS = {"csv", "json"}
VALID_LOAD_TYPES = {"append", "scd1", "scd2"}
CDC_LOAD_TYPES = {"scd1", "scd2"}


def load_feeds(path):
    """Read the list of feeds from a tables.yml file."""
    with open(path) as f:
        return yaml.safe_load(f)["feeds"]


def validate_feed(feed):
    """Raise ValueError if a single feed definition is invalid."""
    name = feed.get("name", "<unnamed>")

    missing = REQUIRED_KEYS - feed.keys()
    if missing:
        raise ValueError(f"Feed '{name}' is missing keys: {sorted(missing)}")
    if feed["format"] not in VALID_FORMATS:
        raise ValueError(f"Feed '{name}' has unsupported format '{feed['format']}'")
    if feed["load_type"] not in VALID_LOAD_TYPES:
        raise ValueError(f"Feed '{name}' has invalid load_type '{feed['load_type']}'")
    if not feed["keys"]:
        raise ValueError(f"Feed '{name}' must define at least one key")
    if feed["load_type"] in CDC_LOAD_TYPES and not feed.get("sequence_by"):
        raise ValueError(f"Feed '{name}' uses {feed['load_type']} but has no sequence_by")
    if "{catalog}" not in feed["source_path"]:
        raise ValueError(f"Feed '{name}' source_path must use the {{catalog}} placeholder")


def build_rows(feeds, catalog):
    """Validate feeds and return rows for <catalog>.config.ingestion_feeds."""
    names = [f.get("name") for f in feeds]
    duplicates = {n for n in names if names.count(n) > 1}
    if duplicates:
        raise ValueError(f"Duplicate feed names: {sorted(duplicates)}")

    rows = []
    for feed in feeds:
        validate_feed(feed)
        rows.append((
            feed["name"],
            feed["source_path"].format(catalog=catalog),
            feed["format"],
            feed["target_table"],
            feed["load_type"],
            list(feed["keys"]),
            feed.get("sequence_by"),
            feed.get("is_active", True),
        ))
    return rows