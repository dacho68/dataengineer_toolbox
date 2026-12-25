from dataeng_toolbox.core.base_platform import BasePlatform
from dataeng_toolbox.model import PlatformType


class SparkLocalPlatform(BasePlatform):
    def __init__(self, spark, sparkutils=None) -> None:
        super().__init__(spark, sparkutils)
        self.platform_type = PlatformType.SPARK_LOCAL
