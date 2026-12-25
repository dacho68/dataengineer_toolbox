from dataeng_toolbox.core.context import Context
from dataeng_toolbox.core.databricks_platform import DatabricksPlatform
from dataeng_toolbox.core.fabric_platform import FabricPlatform
from dataeng_toolbox.model import PlatformType
from dataeng_toolbox.core.spark_local_platform import SparkLocalPlatform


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
        elif platform_type == PlatformType.SPARK_LOCAL:
            return SparkLocalPlatform(spark, sparkutils)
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
            except ImportError:
                platform_type = PlatformType.SPARK_LOCAL
                sparkutils = None
            else:
                platform_type = PlatformType.FABRIC
                sparkutils = mssparkutils

        if spark is None:
            from pyspark.sql import SparkSession

            spark = SparkSession.getActiveSession()
            if spark is None:
                raise RuntimeError("No active Spark session found")

        platform = PlatformFactory.create_platform(platform_type, spark, sparkutils)
        return Context(platform, logger if logger is not None else logging.getLogger(__name__))
