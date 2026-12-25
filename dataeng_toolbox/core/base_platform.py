from dataeng_toolbox.model import PlatformType


class BasePlatform:
    def __init__(self, spark, sparkutils) -> None:
        self.spark = spark
        self.sparkutils = sparkutils
        self.platform_type = PlatformType.UNDEFINED

    def get_spark(self):
        return self.spark

    def get_sparkutils(self):
        return self.sparkutils

    def get_table_url_root(self):
        raise NotImplementedError("Subclasses should implement this method.")
