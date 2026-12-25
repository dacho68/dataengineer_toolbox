"""
DataLoader module for managing data loading operations.

This module provides a singleton DataLoader class for consistent data loading
across the application.
"""

from typing import Optional, Any, Dict
from dataclasses import dataclass, field
from ..model.data_io_model import DataIOModel

@dataclass
class DataFrameInfo:
    name: str
    vtable: DataIOModel

@dataclass
class TableSourceDict:
    """
    Example :

    """
    tables: Dict[str, DataFrameInfo] = field(default_factory=dict)

    def __init__(self, **kwargs: dict[str, Any]) -> None:
        """Deserialize raw {"name": ..., "table": ...} dicts into DataFrameInfo objects."""
        self.tables = {key: DataFrameInfo(**value) for key, value in kwargs.items()}

    def append(self, **kwargs: dict[str, Any]) -> None:
        """Merge additional {"name": ..., "table": ...} entries into tables."""
        self.tables.update({key: DataFrameInfo(**value) for key, value in kwargs.items()})

    def append_or_overwrite(self, **kwargs: dict[str, Any]) -> None:
        """Add new keys, or overwrite the DataFrameInfo of keys that already exist."""
        for key, value in kwargs.items():
            self.tables[key] = DataFrameInfo(**value)



class DataLoader:
    """
    Singleton class for managing data loading operations.
    
    This class ensures only one instance exists throughout the application lifecycle,
    providing a centralized point for data loading functionality.
    """
    
    _instance: Optional['DataLoader'] = None
    
    def __new__(cls) -> 'DataLoader':
        """
        Create or return the existing singleton instance.
        
        Returns:
            DataLoader: The singleton instance of DataLoader.
        """
        if cls._instance is None:
            cls._instance = super(DataLoader, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self) -> None:
        """Initialize the DataLoader singleton."""
        if self._initialized:
            return
        
        self._initialized = True
        self._cache: Dict[str, Any] = {}
        self._config: Dict[str, Any] = {}
    
    def load_data(self, source: str) -> Any:
        """
        Load data from a specified source.
        
        Args:
            source (str): The data source path or identifier.
            
        Returns:
            Any: The loaded data.
        """
        if source in self._cache:
            return self._cache[source]
        
        # TODO: Implement actual data loading logic
        data = None
        self._cache[source] = data
        return data
    
    def set_config(self, config: Dict[str, Any]) -> None:
        """
        Set configuration for the DataLoader.
        
        Args:
            config (Dict[str, Any]): Configuration dictionary.
        """
        self._config.update(config)
    
    def get_config(self) -> Dict[str, Any]:
        """
        Get the current configuration.
        
        Returns:
            Dict[str, Any]: The current configuration dictionary.
        """
        return self._config.copy()
    
    def clear_cache(self) -> None:
        """Clear the data cache."""
        self._cache.clear()
    
    def reset(self) -> None:
        """
        Reset the singleton instance.
        
        This is useful for testing purposes.
        """
        DataLoader._instance = None
