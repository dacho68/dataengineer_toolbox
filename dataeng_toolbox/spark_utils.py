from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import expr

from dataeng_toolbox.core import Context
from dataeng_toolbox.model.data_io_model import DataIOModel
from dataeng_toolbox.model.data_io_model import Constants, FileType, TableType
from dataeng_toolbox.utils import get_logger
from dataeng_toolbox.core import FabricPlatform, PlatformType

logger = get_logger(__name__)


def scd_type1(spark: SparkSession, target_table: str, source_df: DataFrame, 
              composite_keys: list, scd_columns: list) -> None:
    """
    Implements SCD Type 1 using Spark MERGE INTO.
    Updates existing records with new values, inserts new records.
    
    Args:
        spark: SparkSession
        target_table: Target table name
        source_df: Source Spark DataFrame
        composite_keys: List of composite key columns for matching
        scd_columns: List of columns to track changes
    """
    source_df.createOrReplaceTempView("source")
    
    join_condition = " AND ".join([f"target.{col} = source.{col}" for col in composite_keys])
    
    update_set = ", ".join([f"target.{col} = source.{col}" for col in scd_columns])
    
    insert_columns = ", ".join(composite_keys + scd_columns)
    insert_values = ", ".join([f"source.{col}" for col in composite_keys + scd_columns])
    
    merge_sql = f"""
    MERGE INTO {target_table} target
    USING source
    ON {join_condition}
    WHEN MATCHED THEN
        UPDATE SET {update_set}
    WHEN NOT MATCHED THEN
        INSERT ({insert_columns})
        VALUES ({insert_values})
    """
    
    logger.info(f"Executing SCD Type 1 MERGE SQL:\n{merge_sql}")   
    spark.sql(merge_sql)


def scd_type1_with_hash(spark: SparkSession, target_table: str, source_df: DataFrame, 
              composite_keys: list, scd_columns: list, add_key_hash: bool = False, 
              add_data_hash: bool = False, identity_column: str = None) -> None:
    """
    Implements SCD Type 1 using Spark MERGE INTO.
    Updates existing records with new values, inserts new records.
    
    Args:
        spark: SparkSession
        target_table: Target table name
        source_df: Source Spark DataFrame
        composite_keys: List of composite key columns for matching
        scd_columns: List of columns to track changes
        add_key_hash: Whether to add a hash column for the composite key
        add_data_hash: Whether to add a hash column for the SCD columns
        identity_column: Optional identity column for the target table
    """
    source_df.createOrReplaceTempView("source")
    
    if add_key_hash:
        source_df = source_df.withColumn("key_hash", hash(*composite_keys))
        composite_keys.append("key_hash")

    if add_data_hash:
        source_df = source_df.withColumn("data_hash", hash(*scd_columns))
        scd_columns.append("data_hash")

    if identity_column:
        source_df = source_df.withColumn(identity_column, expr("uuid()"))
    
    update_set = ", ".join([f"target.{col} = source.{col}" for col in scd_columns])
    
    insert_columns = ", ".join(composite_keys + scd_columns)
    insert_values = ", ".join([f"source.{col}" for col in composite_keys + scd_columns])
    
    if add_data_hash:
        merge_sql = f"""
        MERGE INTO {target_table} target
        USING source
        ON target.{Constants.COL_KEY_HASH} = source.{Constants.COL_KEY_HASH}
        WHEN MATCHED  AND (
            target.{Constants.COL_DATA_HASH} != source.{Constants.COL_DATA_HASH}
        ) 
        THEN
            UPDATE SET {update_set}
        WHEN NOT MATCHED THEN
            INSERT ({insert_columns})
            VALUES ({insert_values})
        """
    else:
        merge_sql = f"""
        MERGE INTO {target_table} target
        USING source
        ON target.{Constants.COL_KEY_HASH} = source.{Constants.COL_KEY_HASH}
        WHEN MATCHED 
        THEN
            UPDATE SET {update_set}
        WHEN NOT MATCHED THEN
            INSERT ({insert_columns})
            VALUES ({insert_values})
        """

    logger.info(f"Executing SCD Type 1 MERGE SQL:\n{merge_sql}")   
    spark.sql(merge_sql)


def scd_type2(spark, target_table: str, source_df, join_keys: list, 
              scd_columns: list, business_key: str) -> None:
    """
    Implements SCD Type 1 using Spark MERGE INTO.
    
    Args:
        spark: SparkSession
        target_table: Target table name
        source_df: Source DataFrame
        join_keys: List of join key columns
        scd_columns: List of columns to track changes
        business_key: Business key column name
    """
    source_df.createOrReplaceTempView("source")
    
    join_condition = " AND ".join([f"target.{col} = source.{col}" for col in join_keys])
    
    scd_updates = ", ".join([f"target.{col} = source.{col}" for col in scd_columns])
    
    merge_sql = f"""
    MERGE INTO {target_table} target
    USING source
    ON {join_condition}
    WHEN MATCHED AND (
        {" OR ".join([f"target.{col} != source.{col}" for col in scd_columns])}
    ) THEN
        UPDATE SET 
            is_current = false,
            is_deleted = false,
            end_date = current_date()
    WHEN NOT MATCHED THEN
        INSERT ({business_key}, {", ".join(scd_columns)}, is_current, is_deleted, start_date, end_date)
        VALUES (source.{business_key}, {", ".join([f"source.{col}" for col in scd_columns])}, true, false, current_date(), null)
    """
    
    spark.sql(merge_sql)



def get_data_source_url(context: Context, src_model: DataIOModel):

        platform = context.get_platform()
        if platform.platform_type == PlatformType.FABRIC:
            root = platform.get_fabric_root()
            
        if src_model.is_file == False and src_model.table_type == TableType.MANAGED:
            # For Managed Table we return the delta location ( compatible with Delta Lake on fabric and databricks)
            tbl_name = src_model.get_table_full_name()
            context.get_logger().info(f"get_url tbl_name {tbl_name}")
            df = context.get_platform().get_spark().sql(f"DESC DETAIL {tbl_name}")
            location = df.first()["location"]
            return location
        

        # storage mapping
        # if config.platform == PlatformKey.FABRIC and src_model.zone_type == EnumZoneType.LAKEHOUSE:
        #     lakehouse_name = src_model.get_lakehouse_name()
        #     ws_id = config.get_ws_id(lakehouse_name=lakehouse_name)
        #     lk_info = context.dbutils.lakehouse.get(lakehouse_name, ws_id)
        #     root = lk_info['properties']['abfsPath']
        # else:
        #     container = src_model.get_container()
        #     account_name = Helpers.get_storage_account_name(context, src_model.zone_type)
        #     if context.use_dbfs:
        #         root = f"dbfs:/mnt/{account_name}/{container}"
        #     else:
        #         root = config.ADL_ROOT_URL_TEMPLATE.format(
        #             filesystem=container, account=account_name
        #         )

        path = src_model.get_relative_path()
        url = "/".join([root, path])
        context.logger.debug(f"get_url() : {url}")
        return url

def load_file(spark: SparkSession, file_path: str, file_type: FileType) -> DataFrame:
    """
    Loads a file into a Spark DataFrame based on the specified file type.
    
    Args:
        spark: SparkSession
        file_path: Path to the file
        file_type: Type of the file (e.g., CSV, JSON, Parquet)
    
    Returns:
        DataFrame containing the loaded data
    """
    if file_type == FileType.CSV:
        return spark.read.csv(file_path, header=True, inferSchema=True)
    elif file_type == FileType.JSON:
        return spark.read.json(file_path)
    elif file_type == FileType.PARQUET:
        return spark.read.parquet(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")



def load_entity(
        context: Context, tbl_model: DataIOModel) -> Union[DataFrame, None]:
        url = get_data_source_url(context, tbl_model)
        context.logger.info(f"load view : {url}")

def load_json(context: Context, source_url: str) -> DataFrame:
        # not test yet
        # load also all sub-folder
        context.logger.info("read json single line from {0}".format(source_url))
        df = (
            context.spark.read.format("json")
            .load(source_url)
        )
        # df2 = df.withColumn("sourceFile", F.input_file_name())
        return df


def load_json_with_schema(
        context: Context, source_url, st_schema: StructType
    ) -> DataFrame:
        if st_schema is None:
            return load_json(source_url)
        df = context.spark.read.json(source_url, st_schema)
        return df


def load_json_multiline(context:Context, source_url):
        df = (
            context.spark.read.format("json")
            .option("multiline", "true")
            .load(source_url)
        )
        # df2 = df.withColumn("sourceFile", F.input_file_name())
        return df


def load_parquet(context: Context, source_url, include_file_name: bool):
        df = (
            context.spark.read.format("parquet")
            .option("recursiveFileLookup", "true")
            .load(source_url)
        )
        # if include_file_name:
        #    df = df.withColumn("filename", F.input_file_name())
        return df

def load_delta(
        context: Context, source_url, include_file_name: bool
    ) -> DataFrame:
        df = context.spark.read.format("delta").load(source_url)
        # if include_file_name:
        #    df = df.withColumn("filename", F.input_file_name())
        return df

def save_csv(
        context: Context, df: DataFrame, csv_file_loc_model: DataIOModel
    ):
        url = get_url(context, csv_file_loc_model)
        context.logger.info(f"save to {url}")
        df.write.csv(path=url, mode="overwrite", header=True, sep=",")

def load_csv(
        context: Context, source_url: str, include_file_name: bool = False
    ):
        """Load Cvs type file

        Args:
            source_url (string): url to your file/folder. Please also see the
            lake_path proprety

        Returns:
            DataFrame: Spark Data Frame
        """
        infer_schema = "true"
        first_row_is_header = "true"
        delimiter = ","
        df = (
            context.spark.read.format("csv")
            .option("inferSchema", infer_schema)
            .option("header", first_row_is_header)
            .option("sep", delimiter)
            .option("ignoreLeadingWhiteSpace", "true")
            .option("ignoreTrailingWhiteSpace", "true")
            .option("recursiveFileLookup", "true")
            .option("lineSep", "\n")
            .option("multiLine", "true")
            .load(source_url)
        )

        for col in df.columns:
            df = df.withColumnRenamed(col, re.sub(r"[\s,;{}()]", "_", col))

        # if include_file_name:
        #    df = df.withColumn("filename", F.input_file_name())

        return df