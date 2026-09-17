"""
Shared pytest fixtures for Spark tests. A session-scoped local SparkSession
so we don't pay JVM startup cost once per test. These tests need Java + pyspark
installed locally (see docs/spark_setup.md) -- that's expected for Phase 7.
"""

from __future__ import annotations

import pytest

from data_transformation.spark_session import get_spark_session


@pytest.fixture(scope="session")
def spark():
    session = get_spark_session("pytest")
    yield session
    session.stop()
