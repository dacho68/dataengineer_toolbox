from abc import ABC, abstractmethod
import re
from pyspark.sql import DataFrame
from dataeng_toolbox.core import Context, DataIOModel
from pyspark.sql import DataFrame

class FileHandler(ABC):
  
    def __init__(self, context: Context, data_io_model: DataIOModel ):
        """Initialize the file handler."""
        self._context = context
        self._data_io_model = data_io_model
        self._spark = self._context.get_platform().get_spark()

    @abstractmethod
    def read(self) -> DataFrame:
        pass


    @abstractmethod
    def write(self, df: DataFrame) -> None:
        pass



class CSVHandler(FileHandler):

    def _load_csv(
        self, context: Context, source_path: str, include_file_name: bool = False
    ):
        """Load Cvs type file

        Args:
            source_path (string): url to your file/folder. Please also see the
            lake_path property

        Returns:
            DataFrame: Spark Data Frame
        """
        infer_schema = "true"
        first_row_is_header = "true"
        delimiter = ","
        df = (
            self._spark.read.format("csv")
            .option("inferSchema", infer_schema)
            .option("header", first_row_is_header)
            .option("sep", delimiter)
            .option("ignoreLeadingWhiteSpace", "true")
            .option("ignoreTrailingWhiteSpace", "true")
            .option("recursiveFileLookup", "true")
            .option("lineSep", "\n")
            .option("multiLine", "true")
            .load(source_path)
        )

        for col in df.columns:
            df = df.withColumnRenamed(col, re.sub(r"[\s,;{}()]", "_", col))
        return df
    
    def read(self):
        return self._spark.read.csv(self._data_io_model.file_path)

    def write(self, df: DataFrame) -> None:
        df.write.csv(self._data_io_model.file_path, mode="overwrite")


class JSONHandler(FileHandler):

    def read(self) -> DataFrame:
        return self._spark.read.json(self._data_io_model.file_path)

    def write(self, df: DataFrame) -> None:
        df.write.json(self._data_io_model.file_path, mode="overwrite")


class ParquetHandler(FileHandler):

    def read(self) -> DataFrame:
        return self._spark.read.parquet(self._data_io_model.file_path)

    def write(self, df: DataFrame) -> None:
        df.write.parquet(self._data_io_model.file_path, mode="overwrite")