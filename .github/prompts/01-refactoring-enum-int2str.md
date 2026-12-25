# Goal :
refactoring Enum Class from integer to string.

# Input :
given class name for refactoring

# Example :
## Before
```python
class ScdType(Enum):
    UNDEFINED = 0
    SCD0 = 1
    SCD1 = 2
    SCD2 = 3
```
## After
``` python
class ScdType(str, Enum): 
    UNDEFINED = "undefined"
    SCD0 = "scd0"
    SCD1 = "scd1"
    SCD2 = "scd2"
```