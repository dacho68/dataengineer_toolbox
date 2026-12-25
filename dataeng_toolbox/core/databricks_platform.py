from dataeng_toolbox.core.base_platform import BasePlatform
from dataeng_toolbox.model import CloudProviderType, PlatformType


class DatabricksPlatform(BasePlatform):
    def __init__(self, spark, dbutils, cloud_provider=CloudProviderType.AZURE) -> None:
        super().__init__(spark, dbutils)
        self.cloud_provider = cloud_provider
        self.platform_type = PlatformType.DATABRICKS

    def get_table_url_root(self):
        raise NotImplementedError("Subclasses should implement this method.")

    # def get_catalog_storage_url(self, catalog_name: str) -> str:
    #     """Return the full storage URL (e.g. abfss://...) of a Unity Catalog catalog's managed location."""
    #     from databricks.sdk import WorkspaceClient

    #     w = WorkspaceClient()
    #     catalog = w.catalogs.get(catalog_name)
    #     storage_url = catalog.storage_location or catalog.storage_root or w.metastores.summary().storage_root
    #     if not storage_url:
    #         raise RuntimeError(f"Catalog '{catalog_name}' has no storage location.")

    #     return storage_url

    def get_file_storage_url(self, catalog_name: str, table_name: str) -> str:
        # Get the ABFSS URL of a Unity Catalog Volume path
        volume_path = f"/Volumes/{catalog_name}/sch_dforecast/vol_dforecast/CsvMLOutput/2024-09-01/24_months_actuals_01092024.csv"

        # Describe the volume to get the storage location
        storage_info = self.get_spark().sql(f"DESCRIBE VOLUME {catalog_name}.sch_dforecast.vol_dforecast").collect()
        for row in storage_info:
            #print(row)
            print(row["storage_location"])

        # The underlying ABFSS path can also be found via dbutils
        file_info = self.get_sparkutils().fs.ls(volume_path)
        for f in file_info:
            print(f"Name: {f.name}, Path: {f.path}, Size: {f.size}")

    #spark.sql("SHOW TABLES IN cat_dp_dforecast_dev.sch_dforecast").show(truncate=False)
    #df = spark.sql(f"SHOW DATABASES IN {catalog_name}")
    #abfss://dforecast@caeitcacestddpdforecast.dfs.core.windows.net/__unitystorage/schemas/c58af34d-0fa8-4133-a008-f4c180fbefa3/tables/5ccb15c6-7495-4ee1-90f0-8863f4507f2f
    #/Volumes/cat_dp_dforecast_dev/sch_dforecast/vol_dforecast/CsvMLOutput/2024-09-01/24_months_actuals_01092024.csv
    #abfss://dforecast@caeitcacestddpdforecast.dfs.core.windows.net/__unitystorage/schemas/c58af34d-0fa8-4133-a008-f4c180fbefa3/volumes/5ac78280-ff76-4a9d-83d7-afe1ade9c7d9
    #df = spark.sql(f"DESCRIBE CATALOG EXTENDED {catalog_name}")
    #df = spark.sql(f"DESC DETAIL cat_dp_dforecast_dev.sch_dforecast.actual_ram")
