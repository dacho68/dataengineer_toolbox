
from enum import Enum
from pyspark.sql.types import StructField
from typing import Dict, Optional, Union
from pydantic import BaseModel, ConfigDict, field_validator, model_validator
from dataeng_toolbox.model.enum_constant import FileType, TableType, Constants

class JsonConfig(BaseModel):
    json_schema: Dict | None = None
    multiline_flag: bool = False

class FileIOModel(BaseModel):
    root_path: str | None = None
    relative_path: str | None = None
    filename: str | None = None
    file_type: FileType = FileType.UNDEFINED
    json_config : JsonConfig | None = None  

class TableIOModel(BaseModel):
    workspace_name: str | None = None
    lakehouse_name: str = "Default"
    schema_name: str = "dbo"
    table_name: str
    external_path: str | None = None
    table_type: TableType = TableType.UNDEFINED

class DataIOModel(BaseModel):
    """Pydantic model for representing a virtual data source.
        Databricks :
        Database
            workspace_name -> "catalog"
            lakehouse_name -> None
            namespace -> "dbo"

            /Volumes/<catalog>/<schema>/<volume>/<filename>
        
        Fabric :
        Database 
            workspace_name -> "ws_xxxx"
            lakehouse_name -> None
            namespace -> "dbo"
        File
            relative_path : Files/validation/EDA/LineageMetadata/dbo.dim_employee_v1.json
            API path : /lakehouse/default/Files/validation/EDA/LineageMetadata/dbo.dim_employee_v1.json
            ABFS Path : abfss://b0d2e39c-7b09-4479-b4cc-f87acc7eaa4f@onelake.dfs.fabric.microsoft.com/d6cab4f1-480a-43a4-bfa4-c045efce5412/Files/logs/workday/workday-20260727-19-MainThread.log
    """
    model_config = ConfigDict(frozen=False, validate_assignment=True)
    mapping_name: str
    data_model: FileIOModel | TableIOModel
    is_file: bool = True

    @model_validator(mode="after")
    def validate_requires_file_type(self) -> "DataIOModel":
        if self.is_file and self.data_model.file_type == FileType.UNDEFINED:
            raise ValueError(
                f"File-based entities must have a defined file type, got {self.data_model.file_type}"
            )
        return self
    
    @model_validator(mode="after")
    def validate_external_requires_delta(self) -> "DataIOModel":
        """EXTERNAL tables must use DELTA file type."""
        if self.is_file == False and self.data_model.table_type == TableType.EXTERNAL and self.data_model.external_path is None:
            raise ValueError(
                f"EXTERNAL tables must have an external path defined, got {self.data_model.external_path}"
            )
        return self



