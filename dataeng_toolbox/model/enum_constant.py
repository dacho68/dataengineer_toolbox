from enum import Enum

class Constants:
    COL_IDENTITY_KEY = "Identity"
    COL_DATA_HASH = "DataHash"
    COL_KEY_HASH = "KeyHash"
    COL_PARTITION = "Partition"
    COL_ZORDER = "ZOrder"    
    COL_SNAPSHOT_KEY = "SnapshotKey"
    COL_METADATA = "Metadata"
    METADATA_IS_CURRENT = "IsCurrent"
        

    DEFAULT_SCD2_EFFECTIVE_DATE_COL = "EffectiveDate"
    DEFAULT_SCD2_END_DATE_COL = "EndDate"
    DEFAULT_SCD2_IS_CURRENT_COL = "IsCurrent"
    DEFAULT_SCD2_CURRENT_FLAG_VALUE = True
    DEFAULT_SCD2_END_DATE_FAR_FUTURE = "9999-12-31"


class ScdType(str, Enum):
    UNDEFINED = "undefined"
    SCD0 = "scd0"
    SCD1 = "scd1"
    SCD2 = "scd2"

class TableType(str, Enum):
    UNDEFINED = "undefined"
    MANAGED = "managed"
    EXTERNAL = "external" # External table stored outside the managed location  

class FileType(str, Enum):
    UNDEFINED = "undefined"
    CSV = "csv"
    PARQUET = "parquet"
    DELTA = "delta"
    JSON = "json"
    

class IngestionType(str, Enum):
    UNDEFINED = "undefined"
    FULL_LOAD = "full_load"
    INCREMENTAL = "incremental"

class PlatformType(str, Enum):
    UNDEFINED = "undefined"
    DATABRICKS = "databricks"
    FABRIC = "fabric"
    SPARK_LOCAL = "spark_local"
    DUCKDB = "duckdb"

class CloudProviderType(str, Enum):
    UNDEFINED = "undefined"
    AWS = "aws"
    AZURE = "azure"
    GCP = "gcp"