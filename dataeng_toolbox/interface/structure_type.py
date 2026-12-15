import json
from datetime import date, datetime
from decimal import Decimal


# ============================================================
# Base DataType
# ============================================================

class DataType:
    def to_json(self):
        return {"type": self.__class__.__name__}

    def __repr__(self):
        return self.__class__.__name__


# ============================================================
# Primitive Types
# ============================================================

class IntegerType(DataType): pass
class StringType(DataType): pass
class FloatType(DataType): pass
class BooleanType(DataType): pass
class DecimalType(DataType): pass
class DateType(DataType): pass
class TimestampType(DataType): pass


# ============================================================
# Complex Types
# ============================================================

class ArrayType(DataType):
    def __init__(self, element_type):
        self.element_type = element_type

    def to_json(self):
        return {"type": "ArrayType", "element": self.element_type.to_json()}

    def __repr__(self):
        return f"ArrayType({self.element_type})"


class MapType(DataType):
    def __init__(self, key_type, value_type):
        self.key_type = key_type
        self.value_type = value_type

    def to_json(self):
        return {
            "type": "MapType",
            "key": self.key_type.to_json(),
            "value": self.value_type.to_json()
        }

    def __repr__(self):
        return f"MapType({self.key_type}, {self.value_type})"


# ============================================================
# StructField
# ============================================================

class StructField:
    def __init__(self, name, dtype, nullable=True, metadata=None):
        self.name = name
        self.dtype = dtype
        self.nullable = nullable
        self.metadata = metadata or {}

    def to_json(self):
        return {
            "name": self.name,
            "type": self.dtype.to_json(),
            "nullable": self.nullable,
            "metadata": self.metadata
        }

    def __repr__(self):
        return f"StructField({self.name}, {self.dtype}, nullable={self.nullable})"


# ============================================================
# StructType
# ============================================================

class StructType(DataType):
    def __init__(self, fields=None):
        self.fields = fields or []

    def add(self, field):
        self.fields.append(field)
        return self

    def field_names(self):
        return [f.name for f in self.fields]

    def to_json(self):
        return {
            "type": "StructType",
            "fields": [f.to_json() for f in self.fields]
        }

    def __repr__(self):
        return "StructType([" + ", ".join(repr(f) for f in self.fields) + "])"


    # --------------------------------------------------------
    # Validation
    # --------------------------------------------------------
    def validate(self, data):
        if not isinstance(data, dict):
            raise TypeError("StructType expects a dict")

        for field in self.fields:
            name = field.name

            if name not in data:
                if not field.nullable:
                    raise ValueError(f"Missing required field: {name}")
                continue

            value = data[name]

            if value is None:
                if not field.nullable:
                    raise ValueError(f"Field {name} cannot be null")
                continue

            self._validate_type(field.dtype, value, name)


    def _validate_type(self, dtype, value, name):
        if isinstance(dtype, StructType):
            dtype.validate(value)

        elif isinstance(dtype, ArrayType):
            if not isinstance(value, list):
                raise TypeError(f"Field {name} must be a list")
            for item in value:
                self._validate_type(dtype.element_type, item, name)

        elif isinstance(dtype, MapType):
            if not isinstance(value, dict):
                raise TypeError(f"Field {name} must be a dict")
            for k, v in value.items():
                self._validate_type(dtype.key_type, k, name)
                self._validate_type(dtype.value_type, v, name)

        else:
            expected = {
                IntegerType: int,
                StringType: str,
                FloatType: float,
                BooleanType: bool,
                DecimalType: Decimal,
                DateType: date,
                TimestampType: datetime,
            }.get(type(dtype))

            if expected and not isinstance(value, expected):
                raise TypeError(f"Field {name} expected {expected}, got {type(value)}")


    # --------------------------------------------------------
    # Spark Conversion
    # --------------------------------------------------------
    def to_spark(self):
        import pyspark.sql.types as T

        def convert(dtype):
            if isinstance(dtype, IntegerType): return T.IntegerType()
            if isinstance(dtype, StringType): return T.StringType()
            if isinstance(dtype, FloatType): return T.FloatType()
            if isinstance(dtype, BooleanType): return T.BooleanType()
            if isinstance(dtype, DecimalType): return T.DecimalType(38, 18)
            if isinstance(dtype, DateType): return T.DateType()
            if isinstance(dtype, TimestampType): return T.TimestampType()

            if isinstance(dtype, ArrayType):
                return T.ArrayType(convert(dtype.element_type))

            if isinstance(dtype, MapType):
                return T.MapType(convert(dtype.key_type), convert(dtype.value_type))

            if isinstance(dtype, StructType):
                return T.StructType([
                    T.StructField(f.name, convert(f.dtype), f.nullable)
                    for f in dtype.fields
                ])

        return convert(self)


    # --------------------------------------------------------
    # DuckDB Conversion
    # --------------------------------------------------------
    def to_duckdb(self):
        def convert(dtype):
            if isinstance(dtype, IntegerType): return "INTEGER"
            if isinstance(dtype, StringType): return "VARCHAR"
            if isinstance(dtype, FloatType): return "DOUBLE"
            if isinstance(dtype, BooleanType): return "BOOLEAN"
            if isinstance(dtype, DecimalType): return "DECIMAL(38,18)"
            if isinstance(dtype, DateType): return "DATE"
            if isinstance(dtype, TimestampType): return "TIMESTAMP"

            if isinstance(dtype, ArrayType):
                return f"{convert(dtype.element_type)}[]"

            if isinstance(dtype, MapType):
                return f"MAP<{convert(dtype.key_type)}, {convert(dtype.value_type)}>"

            if isinstance(dtype, StructType):
                inner = ", ".join(
                    f"{f.name} {convert(f.dtype)}"
                    for f in dtype.fields
                )
                return f"STRUCT({inner})"

        return convert(self)


    # --------------------------------------------------------
    # Type inference
    # --------------------------------------------------------
    @staticmethod
    def infer(obj):
        if isinstance(obj, dict):
            fields = []
            for k, v in obj.items():
                fields.append(StructField(k, StructType.infer(v)))
            return StructType(fields)

        if isinstance(obj, list):
            if not obj:
                return ArrayType(StringType())
            return ArrayType(StructType.infer(obj[0]))

        if isinstance(obj, int): return IntegerType()
        if isinstance(obj, float): return FloatType()
        if isinstance(obj, str): return StringType()
        if isinstance(obj, bool): return BooleanType()
        if isinstance(obj, Decimal): return DecimalType()
        if isinstance(obj, date): return DateType()
        if isinstance(obj, datetime): return TimestampType()

        return StringType()
