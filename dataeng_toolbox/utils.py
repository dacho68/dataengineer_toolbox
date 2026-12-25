"""
Utility functions for DataEng Toolbox.
"""

import logging


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """
    Get or create a logger instance.
    
    Args:
        name: Logger name (typically __name__)
        level: Logging level (default: logging.INFO)
        
    Returns:
        logging.Logger: Configured logger instance
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    logger.setLevel(level)
    return logger


def snake_to_lower_camel(snake_str):
    # Split the snake case string into words and iterate over them
    words = snake_str.lower().split("_")
    # Capitalize the first letter of each word except the first one
    camel_case_str = words[0] + "".join(word.capitalize() for word in words[1:])
    return camel_case_str