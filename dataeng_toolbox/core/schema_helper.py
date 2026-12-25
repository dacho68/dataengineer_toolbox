
from abc import abstractmethod
from typing import List, Union

from pyspark.sql import DataFrame
from pyspark.sql.types import BooleanType, DataType, DateType, StructField, StructType, StringType, TimestampType

from dataeng_toolbox.core import Context

from dataeng_toolbox.model import FileType, ColumnModel, Constants



class SchemaHelper:

    def __init__(self, schema: StructType):
        self.schema = schema

    # @staticmethod
    # def add_if_not_exist_curated_metadata_fields(schema) -> StructType:
    #     field_names = [f.name for f in schema.fields]

    #     if FlowConstant.nkhash in field_names:
    #         return

    #     fields = [
    #         StructField(FlowConstant.curated_timestamp, TimestampType(),
    #                     True, metadata={"metadata": True}),
    #         StructField(FlowConstant.is_current, BooleanType(),
    #                     True, metadata={"metadata": True}),
    #         StructField(FlowConstant.is_deleted, BooleanType(),
    #                     True, metadata={"metadata": True}),
    #     ]

    #     # if FlowConstant.nkhash not in field_names:
    #     #     fields.append(StructField(FlowConstant.nkhash, StringType(), False))

    #     schema.fields.extend(fields)
    #     return schema

    # @staticmethod
    # def add_if_not_exist_consumption_metadata_fields(schema) -> StructType:
    #     field_names = [f.name for f in schema.fields]

    #     if FlowConstant.is_current in field_names:
    #         return

    #     fields = [
    #         StructField(FlowConstant.source_name, StringType(), True, metadata={FlowConstant.metadata: True}),
    #         StructField(FlowConstant.is_current, BooleanType(), True, metadata={FlowConstant.metadata: True}),
    #         StructField(FlowConstant.is_deleted, BooleanType(), True,
    #                     metadata={FlowConstant.metadata: True}),
    #         StructField(FlowConstant.record_created_date, TimestampType(),
    #                     True, metadata={FlowConstant.metadata: True}),
    #         StructField(FlowConstant.record_last_updated_date, TimestampType(),
    #                     True, metadata={FlowConstant.metadata: True}),
    #         StructField(FlowConstant.record_created_by_name, StringType(),
    #                     True, metadata={FlowConstant.metadata: True}),
    #         StructField(FlowConstant.record_last_updated_by_name, StringType(),
    #                     True, metadata={FlowConstant.metadata: True}),
    #         StructField(FlowConstant.record_created_by_pipeline_runid,
    #                     StringType(), True, metadata={FlowConstant.metadata: True}),
    #         StructField(FlowConstant.record_last_updated_by_pipeline_runid, StringType(), True, metadata={FlowConstant.metadata: True})]
    #     schema.fields.extend(fields)
    #     return schema

    @staticmethod
    def add_col_if_not_exist(schema: StructType, col_name: str, dtype: DataType) -> StructType:
        field_names = [f.name for f in schema.fields]
        if col_name not in field_names:
            schema.fields.append(StructField(col_name, dtype, False))
        return schema

    # @staticmethod
    # def add_if_not_exist_nkhash(schema) -> StructType:
    #     field_names = [f.name for f in schema.fields]
    #     if "nkHash" not in field_names:
    #         schema.fields.append(StructField("nkHash", StringType(), False))
    #     return schema

    # @staticmethod
    # def add_if_not_exist_nkhash_rowhash(schema) -> StructType:
    #     schema = SchemaHelper.add_col_if_not_exist(
    #         schema, FlowConstant.metadata_nkhash, StringType())
    #     schema = SchemaHelper.add_col_if_not_exist(
    #         schema, FlowConstant.metadata_rowhash, StringType())

    #     return schema

    def _get_cols_with_metadata_key(self, metadata_key_name: str) -> List[ColumnModel]:
        col_models = []
        schema = self.schema
        if schema is None:
            return []
        for field in schema.fields:
            if metadata_key_name in field.metadata:
                col_model = ColumnModel(
                    field.name, field.dataType, field.nullable, field.metadata
                )
                col_models.append(col_model)
        return col_models

    @property
    def partition_columns(self) -> List[ColumnModel]:
        partitions = self._get_cols_with_metadata_key(Constants.COL_PARTITION)
        partitions.sort(key=lambda p: p.metadata[Constants.COL_PARTITION])
        return partitions

    @property
    def zorder_columns(self) -> List[ColumnModel]:
        zorder = self._get_cols_with_metadata_key(Constants.COL_ZORDER)
        return zorder

    @property
    def data_hash_columns(self) -> List[ColumnModel]:
        row_hash = self._get_cols_with_metadata_key(Constants.COL_DATA_HASH)
        return row_hash

    @property
    def key_hash_columns(self) -> List[ColumnModel]:
        nk_hash = self._get_cols_with_metadata_key(Constants.COL_KEY_HASH)
        return nk_hash

    # @property
    # def metadata_columns(self) -> List[ColumnModel]:
    #     metadata_cols = self._get_cols_with_metadata_key(FlowConstant.metadata)
    #     return metadata_cols


    @property
    def identity_column(self) -> Union[ColumnModel, None]:
        """return the column identity"""
        cols = self._get_cols_with_metadata_key(Constants.COL_IDENTITY_KEY)
        if len(cols) == 0:
            return None
        elif len(cols) == 1:
            return cols[0]
        else:
            raise Exception(message="Entity has more than one identity column")

    @property
    def snapshot_key_column(self) -> Union[ColumnModel, None]:
        """return the column snapshot"""
        cols = self._get_cols_with_metadata_key(Constants.COL_SNAPSHOT_KEY)
        if len(cols) == 0:
            return None
        elif len(cols) == 1:
            return cols[0]
        else:
            raise Exception(message="Entity has more than one snapshot key column")

    @property
    def columns_without_identity_and_metadata(self) -> List[ColumnModel]:
        cols = []
        schema = self.schema
        if schema is None:
            return []

        for field in schema.fields:
            col_model = ColumnModel(
                field.name, field.dataType, field.nullable, field.metadata
            )
            if not col_model.is_identity() and not col_model.is_metadata():
                cols.append(col_model)
        return cols

    @property
    def all_columns_without_identity(self) -> List[ColumnModel]:
        std_cols = []
        schema = self.schema
        if schema is None:
            return []
        for field in schema.fields:
            col_model = ColumnModel(
                field.name, field.dataType, field.nullable, field.metadata
            )
            if not col_model.is_identity():
                std_cols.append(col_model)
        return std_cols

    @property
    def all_columns(self) -> List[ColumnModel]:
        std_cols = []
        schema = self.schema
        if schema is None:
            return []
        for field in schema.fields:
            col_model = ColumnModel(
                field.name, field.dataType, field.nullable, field.metadata
            )

            std_cols.append(col_model)
        return std_cols


    def print_and_convert_to_camel_case(self) -> str:
        from dataeng_toolbox.utils import snake_to_lower_camel
        cols = []
        buf = "StructType(["
        for field in self.schema.fields:
            col_model = ColumnModel(
                snake_to_lower_camel(field.name),
                field.dataType,
                field.nullable,
                field.metadata,
            )
            txt = col_model.to_str()
            cols.append(f"{txt}\n")
        fields = ",".join(cols)
        buf = f"{buf}\n{fields}\n)]"
        return buf
