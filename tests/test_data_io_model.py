"""
Unit tests for deserializing JSON into DataIOModel instances.
"""

import json

import pytest
from pydantic import ValidationError

from dataeng_toolbox.model.data_io_model import (
    DataIOModel,
    FileIOModel,
    JsonConfig,
    TableIOModel,
)
from dataeng_toolbox.model.enum_constant import FileType, TableType


def _load(payload: dict) -> DataIOModel:
    return DataIOModel.model_validate_json(json.dumps(payload))


class TestFileDeserialization:
    def test_full_file_model(self):
        model = _load(
            {
                "mapping_name": "employees",
                "is_file": True,
                "data_model": {
                    "root_path": "/lakehouse/default",
                    "relative_path": "Files/validation",
                    "filename": "dim_employee.json",
                    "file_type": "json",
                    "json_config": {
                        "json_schema": {"type": "struct"},
                        "multiline_flag": True,
                    },
                },
            }
        )
        assert model.mapping_name == "employees"
        assert model.is_file is True
        assert isinstance(model.data_model, FileIOModel)
        assert model.data_model.root_path == "/lakehouse/default"
        assert model.data_model.relative_path == "Files/validation"
        assert model.data_model.filename == "dim_employee.json"
        assert model.data_model.file_type is FileType.JSON
        assert isinstance(model.data_model.json_config, JsonConfig)
        assert model.data_model.json_config.json_schema == {"type": "struct"}
        assert model.data_model.json_config.multiline_flag is True

    def test_is_file_defaults_to_true(self):
        model = _load({"mapping_name": "m", "data_model": {"file_type": "csv"}})
        assert model.is_file is True
        assert isinstance(model.data_model, FileIOModel)
        assert model.data_model.file_type is FileType.CSV

    def test_optional_file_fields_default_to_none(self):
        model = _load({"mapping_name": "m", "data_model": {"file_type": "parquet"}})
        assert model.data_model.root_path is None
        assert model.data_model.relative_path is None
        assert model.data_model.filename is None
        assert model.data_model.json_config is None

    def test_json_config_defaults(self):
        model = _load(
            {"mapping_name": "m", "data_model": {"file_type": "json", "json_config": {}}}
        )
        assert model.data_model.json_config.json_schema is None
        assert model.data_model.json_config.multiline_flag is False

    @pytest.mark.parametrize(
        "value,expected",
        [
            ("csv", FileType.CSV),
            ("parquet", FileType.PARQUET),
            ("delta", FileType.DELTA),
            ("json", FileType.JSON),
        ],
    )
    def test_file_type_values(self, value, expected):
        model = _load({"mapping_name": "m", "data_model": {"file_type": value}})
        assert model.data_model.file_type is expected

    def test_file_with_undefined_file_type_rejected(self):
        with pytest.raises(ValidationError, match="defined file type"):
            _load({"mapping_name": "m", "data_model": {"file_type": "undefined"}})

    def test_file_with_missing_file_type_rejected(self):
        with pytest.raises(ValidationError, match="defined file type"):
            _load({"mapping_name": "m", "data_model": {"filename": "a.csv"}})

    def test_invalid_file_type_rejected(self):
        with pytest.raises(ValidationError):
            _load({"mapping_name": "m", "data_model": {"file_type": "xml"}})


class TestTableDeserialization:
    def test_full_table_model(self):
        model = _load(
            {
                "mapping_name": "orders",
                "is_file": False,
                "data_model": {
                    "workspace_name": "ws_1234",
                    "lakehouse_name": "lh",
                    "schema_name": "sales",
                    "table_name": "orders",
                    "external_path": "abfss://x/y",
                    "table_type": "external",
                },
            }
        )
        assert isinstance(model.data_model, TableIOModel)
        assert model.is_file is False
        assert model.data_model.workspace_name == "ws_1234"
        assert model.data_model.lakehouse_name == "lh"
        assert model.data_model.schema_name == "sales"
        assert model.data_model.table_name == "orders"
        assert model.data_model.external_path == "abfss://x/y"
        assert model.data_model.table_type is TableType.EXTERNAL

    def test_table_defaults(self):
        model = _load(
            {
                "mapping_name": "m",
                "is_file": False,
                "data_model": {"table_name": "t"},
            }
        )
        assert isinstance(model.data_model, TableIOModel)
        assert model.data_model.workspace_name is None
        assert model.data_model.lakehouse_name == "Default"
        assert model.data_model.schema_name == "dbo"
        assert model.data_model.external_path is None
        assert model.data_model.table_type is TableType.UNDEFINED

    def test_managed_table(self):
        model = _load(
            {
                "mapping_name": "m",
                "is_file": False,
                "data_model": {"table_name": "t", "table_type": "managed"},
            }
        )
        assert model.data_model.table_type is TableType.MANAGED

    def test_external_table_without_path_rejected(self):
        with pytest.raises(ValidationError, match="external path"):
            _load(
                {
                    "mapping_name": "m",
                    "is_file": False,
                    "data_model": {"table_name": "t", "table_type": "external"},
                }
            )


class TestInvalidPayloads:
    def test_missing_mapping_name_rejected(self):
        with pytest.raises(ValidationError):
            _load({"data_model": {"file_type": "csv"}})

    def test_missing_data_model_rejected(self):
        with pytest.raises(ValidationError):
            _load({"mapping_name": "m"})

    def test_malformed_json_rejected(self):
        with pytest.raises(ValidationError):
            DataIOModel.model_validate_json("{not valid json")

    def test_wrong_type_for_is_file_rejected(self):
        with pytest.raises(ValidationError):
            _load(
                {
                    "mapping_name": "m",
                    "is_file": "maybe",
                    "data_model": {"file_type": "csv"},
                }
            )


class TestRoundTrip:
    @pytest.mark.parametrize(
        "payload",
        [
            {
                "mapping_name": "f",
                "is_file": True,
                "data_model": {"filename": "a.parquet", "file_type": "parquet"},
            },
            {
                "mapping_name": "t",
                "is_file": False,
                "data_model": {"table_name": "t", "table_type": "managed"},
            },
        ],
    )
    def test_json_round_trip_preserves_model(self, payload):
        original = _load(payload)
        restored = DataIOModel.model_validate_json(original.model_dump_json())
        assert restored == original
        assert type(restored.data_model) is type(original.data_model)

    def test_model_validate_from_dict_matches_json(self):
        payload = {
            "mapping_name": "f",
            "data_model": {"filename": "a.csv", "file_type": "csv"},
        }
        assert DataIOModel.model_validate(payload) == _load(payload)
