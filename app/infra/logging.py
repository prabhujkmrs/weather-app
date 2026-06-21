import logging
import sys
from typing import Optional

# Module-level logger cache to ensure same logger instance across imports
_logger_cache: dict = {}


def get_logger(name: Optional[str] = None, level: int = logging.INFO) -> logging.Logger:
    """
    Get or create a logger instance with centralized configuration.
    
    """
    
    # Use provided name or default to root logger
    logger_name = name or "weather-app"
    
    # Return cached logger if already configured
    if logger_name in _logger_cache:
        return _logger_cache[logger_name]
    
    # Create new logger
    logger = logging.getLogger(logger_name)
    logger.setLevel(level)
    
    # Configure console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    
    # Create formatter: [TIMESTAMP] LEVEL [MODULE_NAME] - MESSAGE
    formatter = logging.Formatter(
        fmt="[%(asctime)s] %(levelname)-8s [%(name)s] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    console_handler.setFormatter(formatter)
    
    # Add handler to logger
    logger.addHandler(console_handler)
    
    # Prevent propagation to root logger (avoid duplicate logs)
    logger.propagate = False
    
    # Cache the logger
    _logger_cache[logger_name] = logger
    
    return logger


def set_log_level(name: Optional[str] = None, level: int = logging.INFO) -> None:
    logger_name = name or "weather-app"
    logger = logging.getLogger(logger_name)
    
    if logger.handlers:
        for handler in logger.handlers:
            handler.setLevel(level)
    
    logger.setLevel(level)
