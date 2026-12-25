"""Core classes and platform abstractions for DataEng Toolbox."""

from dataeng_toolbox.core.base_platform import BasePlatform
from dataeng_toolbox.core.context import Context
from dataeng_toolbox.core.databricks_platform import DatabricksPlatform
from dataeng_toolbox.core.fabric_platform import FabricPlatform
from dataeng_toolbox.core.platform_factory import PlatformFactory
from dataeng_toolbox.core.spark_local_platform import SparkLocalPlatform

__all__ = [
    "BasePlatform",
    "Context",
    "DatabricksPlatform",
    "FabricPlatform",
    "PlatformFactory",
    "SparkLocalPlatform",
]
