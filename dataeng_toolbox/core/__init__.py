# ---------------------------------------------------------------------------
# File History
# ---------------------------------------------------------------------------
# 2026-02-28  Initial creation
# ---------------------------------------------------------------------------

"""
Core module for DataEng Toolbox.

This module contains the main Core class with essential functionality.
"""

from typing import Dict
from unicodedata import name

from dataeng_toolbox.model import CloudProvider, PlatformType


class BasePlatform:
    def __init__(self, spark, sparkutils) -> None:
        self.spark = spark
        self.sparkutils = sparkutils

    def get_spark(self):
        return self.spark
    
    def get_sparkutils(self):
        return self.sparkutils
    
class DatabricksPlatform(BasePlatform):
    def __init__(self, spark, dbutils, cloud_provider = CloudProvider.AZURE) -> None:
        super().__init__(spark, dbutils)
        self.cloud_provider = cloud_provider

    
class FabricPlatform(BasePlatform):
    def __init__(self, spark, dbutils) -> None:
        super().__init__(spark, dbutils)

class Context:
    def __init__(self, platform: BasePlatform,  logger) -> None:
        self.__platform__ = platform
        self.__logger__ = logger
        self.__custom_properties__ = {} 

    def get_platform(self) -> BasePlatform:
        return self.__platform__

    def get_logger(self):
        return self.__logger__

    def set_property(self, key: str, value):
        """Set a custom property in the context."""
        self.__custom_properties__[key] = value
    
    def get_property(self, key: str):
        """Get a custom property from the context."""
        return self.__custom_properties__.get(key, None)    

class PlatformFactory:
    @staticmethod
    def create_platform(platform_type: PlatformType, spark=None, sparkutils=None):
        """Factory method to create platform instances."""
        if platform_type == PlatformType.DATABRICKS:
            if sparkutils is None:
                from pyspark.dbutils import DBUtils
                sparkutils = DBUtils(spark)
            return DatabricksPlatform(spark, sparkutils)
        elif platform_type == PlatformType.FABRIC:
            if sparkutils is None:
                from notebookutils import mssparkutils
                sparkutils = mssparkutils
            return FabricPlatform(spark, sparkutils)
        else:
            raise ValueError(f"Unsupported platform type: {platform_type}")

    @staticmethod
    def create_context(spark=None, logger=None):
        """Detect the runtime and create a context for its platform."""
        import logging
        import os

        if os.environ.get("DATABRICKS_RUNTIME_VERSION"):
            platform_type = PlatformType.DATABRICKS
            sparkutils = None
        else:
            try:
                from notebookutils import mssparkutils
            except ImportError as exc:
                raise RuntimeError("Unsupported runtime: expected Fabric or Databricks") from exc
            platform_type = PlatformType.FABRIC
            sparkutils = mssparkutils

        if spark is None:
            from pyspark.sql import SparkSession
            spark = SparkSession.getActiveSession()
            if spark is None:
                raise RuntimeError("No active Spark session found")

        platform = PlatformFactory.create_platform(platform_type, spark, sparkutils)
        return Context(platform, logger if logger is not None else logging.getLogger(__name__))
        