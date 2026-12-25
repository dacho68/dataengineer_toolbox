from pyspark.sql.types import StructField
from dataeng_toolbox.model.enum_constant import Constants


class ColumnModel(StructField):
    def __init__(self, *arg, **kwargs) -> None:
        super().__init__(*arg, **kwargs)

    def is_identity(self) -> bool:
        """Check if the column is an identity column."""
        if Constants.COL_IDENTITY_KEY in self.metadata:
            return self.metadata[Constants.COL_IDENTITY_KEY] is True
        return False

    def is_metadata(self) -> bool:
        """Check if the column is a metadata column."""
        if Constants.COL_METADATA in self.metadata:
            return self.metadata[Constants.COL_METADATA] is True
        return False   

    def to_str(self) -> str:
        """Convert the column model to a string representation."""
        return f"ColumnModel(name={self.name}, dataType={self.dataType}, nullable={self.nullable}, metadata={self.metadata})" 
    
