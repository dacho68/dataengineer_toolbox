"""
Unit tests for platform classes and PlatformFactory in dataeng_toolbox.core.
"""

import logging
from unittest.mock import MagicMock

import pytest

from dataeng_toolbox.core import (
    BasePlatform,
    Context,
    PlatformFactory,
    SparkLocalPlatform,
)
from dataeng_toolbox.model import PlatformType


class TestSparkLocalPlatform:
    def test_instantiation_defaults_sparkutils_to_none(self):
        spark = MagicMock()
        platform = SparkLocalPlatform(spark)
        assert isinstance(platform, BasePlatform)
        assert platform.get_spark() is spark
        assert platform.get_sparkutils() is None

    def test_instantiation_with_sparkutils(self):
        spark = MagicMock()
        sparkutils = MagicMock()
        platform = SparkLocalPlatform(spark, sparkutils)
        assert platform.get_spark() is spark
        assert platform.get_sparkutils() is sparkutils


class TestPlatformFactorySparkLocal:
    def test_create_platform_spark_local(self):
        spark = MagicMock()
        platform = PlatformFactory.create_platform(PlatformType.SPARK_LOCAL, spark=spark)
        assert isinstance(platform, SparkLocalPlatform)
        assert platform.get_spark() is spark
        assert platform.get_sparkutils() is None

    def test_create_context_falls_back_to_spark_local(self, monkeypatch):
        monkeypatch.delenv("DATABRICKS_RUNTIME_VERSION", raising=False)
        spark = MagicMock()
        logger = logging.getLogger("test_spark_local")

        ctx = PlatformFactory.create_context(spark=spark, logger=logger)

        assert isinstance(ctx, Context)
        assert isinstance(ctx.get_platform(), SparkLocalPlatform)
        assert ctx.get_platform().get_spark() is spark
        assert ctx.get_platform().get_sparkutils() is None
        assert ctx.get_logger() is logger

    def test_create_platform_unsupported_raises(self):
        with pytest.raises(ValueError, match="Unsupported platform type"):
            PlatformFactory.create_platform(PlatformType.UNDEFINED)
