
from abc import abstractmethod
from typing import List, Union

from pyspark.sql import DataFrame
from pyspark.sql.types import BooleanType, DateType, StructField, StructType, StringType, TimestampType

from dataeng_toolbox.core import Context
from dataeng_toolbox.model.enum_constant import ScdType, TableType, FileType, Constants

from dataeng_toolbox.model import FileType, DataIOModel

_FILE_TYPE_TO_FORMAT = {
    FileType.UNDEFINED: "delta",
    FileType.DELTA: "delta",
    FileType.PARQUET: "parquet",
    FileType.CSV: "csv",
    FileType.JSON: "json",
}


# class FlowConstant:
#     # For Consumption metadata section only
#     metadata = "metadata"
#     metadata_identity = "identity"
#     metadata_srcsoft_delete = "src_soft_delete"
#     metadata_snapshot_key = "snapshot_key"
#     metadata_nkhash = "nk_hash"
#     metadata_rowhash = "row_hash"
#     # For curated metadata section only
#     metadata_curated_ckey = "ckey"  #can only have 1 composite key per entity
#     metadata_curated_pk = "pk"
#     metadata_w_encrypt = "w_encrypt"
#     metadata_r_decrypt = "r_decrypt"

#     curated_timestamp: str = "curatedTimestamp"
#     # General/Common section
#     is_current: str = "isCurrent"
#     is_deleted: str = "isDeleted"
#     nkhash: str = "nk_hash"
#     rowhash: str = "row_hash"
#     rebuild_entities = "rebuild_entities"
#     partition: str = "partition"
#     shared_services = "shared-services"
#     source_name = "sourceName"
#     raw_timestamp: str = "rawTimestamp"
#     record_created_date = "recordCreatedDate"
#     record_last_updated_date = "recordLastUpdatedDate"
#     record_created_by_name = "recordCreatedByName"
#     record_last_updated_by_name = "recordLastUpdatedByName"
#     record_last_updated_by_pipeline_runid = "recordLastUpdatedByPipelineRunId"
#     record_created_by_pipeline_runid = "recordCreatedByPipelineRunId"


class BaseTable:

    def create_empty_table(self):
        raise NotImplementedError

    @abstractmethod
    def get_schema(self) -> StructType:
        raise NotImplementedError

    @abstractmethod
    def get_output_model(self) -> DataIOModel:
        """Get the virtual table metadata for the entity."""
        raise NotImplementedError
    
    def get_table_name(self) -> str:
        """Return the qualified table name derived from the DataSourceModel."""
        _vtable = self.get_output_model()
        parts = [p for p in (_vtable.root_path, _vtable.namespace, _vtable.name) if p]
        table_name = ".".join(parts)
        if _vtable.version:
            table_name += f"_{_vtable.version}"
        return table_name   
   
    
class BaseEntity(BaseTable):
    """Base class for all entities."""
    def __init__(self, context: Context) -> None:
        self._context = context
        self._scd_type = ScdType.UNDEFINED   

    def get_scd_type(self) -> ScdType:
        """Get the SCD type of the entity."""
        return self._scd_type

    def get_context(self) -> Context:
        """Get the context of the entity."""
        return self._context

    def create_empty_table(self) -> None:
        """Create an empty table in Spark using the entity's output schema if it does not exist."""
        spark = self._context.get_platform().get_spark()
        schema = self.get_schema()
        # fmt = _FILE_TYPE_TO_FORMAT.get(self.get_data_source_model().file_type, "delta")

        # writer = spark.createDataFrame([], schema).write.format(fmt).mode("ignore")
        # if self.get_data_source_model().table_type == TableType.EXTERNAL:
        #     if not self.get_data_source_model().file_path:
        #         raise ValueError("file_path must be set for EXTERNAL tables.")
        #     writer = writer.option("path", self.get_data_source_model().file_path)

        #writer.saveAsTable(self.get_table_name())
        pass

    @abstractmethod
    def apply_transformations(self) -> DataFrame:
        """Apply transformations to the DataFrame."""
        raise NotImplementedError("Subclasses must implement this method.")

    def initalize_state(self) -> None:
        """Initialize any state or dependencies for the entity."""
        pass  # Optional to implement in subclasses

    def finalize_state(self) -> None:
        """Finalize any state or dependencies for the entity."""
        pass  # Optional to implement in subclasses


class SilverEntity(BaseEntity):
    def __init__(self, context: Context) -> None:
        super().__init__(context)

    def _get_dependencies(self) -> list[DataIOModel]:
        """Get the list of dependency entities for the bronze entity."""
        return []
    
    def _load_dependencies(self) -> None:
        """Load dependencies for the bronze entity."""
        dependencies = self._get_dependencies()
        for dependency in dependencies:
            pass  # Implement loading logic here    

