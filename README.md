# DataEngineerToolbox
1. Set up virtual environment with python 3.13
```
>uv venv --python 3.13 .venv
>.venv\Scripts\activate
```
2. Install pip
```
python -m ensurepip --upgrade
```

3. Install build dependencies

```
pip install build
```
4. Install package dependencies
```
pip install -e .
```
5. Build the wheel
```
python -m build
```
This will generate two files in the dist folder:

- dataeng_toolbox-0.1.0.tar.gz (source distribution)
- dataeng_toolbox-0.1.0-py3-none-any.whl (wheel)

6. (Optional) Publish to PyPI

```
pip install twine
twine upload dist/*
```

You will be prompted for your PyPI username and password.

# Run Unit Tests
## Run with verbose output and coverage
pytest --cov=dataeng_toolbox

## Run specific test file
pytest tests\test_vtable_model.py

## Run specific test class
pytest tests\test_vtable_serialization.py::TestVTableListSerialization

## Run specific test method
pytest tests\test_vtable_serialization.py::TestVTableListSerialization::test_dumps_returns_string

7. (Optional) install development environment
pip install -r .\requirement_dev.txt