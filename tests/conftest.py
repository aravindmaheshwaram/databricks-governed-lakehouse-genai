import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "config"))
sys.path.insert(0, str(ROOT / "pipelines"))
sys.path.insert(0, str(ROOT / "genai"))


@pytest.fixture(scope="session")
def spark():
    """Reuse the active Spark session on Databricks; start a local one elsewhere (CI)."""
    from pyspark.sql import SparkSession

    active = SparkSession.getActiveSession()
    if active is not None:
        return active
    return (SparkSession.builder
            .master("local[1]")
            .appName("unit-tests")
            .config("spark.ui.enabled", "false")
            .getOrCreate())