"""
Structured Logging Configuration

Uses loguru for:
- JSON-formatted logs
- trace_id propagation
- Structured context
- No silent failures
"""

import sys
from loguru import logger
from datetime import datetime
from typing import Optional


def get_logger(name: str):
    """
    Get configured logger for module
    
    Args:
        name: Module name (__name__)
    
    Returns:
        Configured logger instance
    """
    # Remove default handler
    logger.remove()
    
    # Add JSON-structured handler to stdout
    logger.add(
        sys.stdout,
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} | {extra[trace_id]} | {message}",
        level="INFO",
        serialize=False,  # Human-readable for development
        backtrace=True,
        diagnose=True
    )
    
    # Add JSON handler to file
    logger.add(
        "logs/analytics_{time:YYYY-MM-DD}.log",
        format="{message}",
        level="DEBUG",
        serialize=True,  # JSON format
        rotation="00:00",  # Rotate daily
        retention="30 days",
        compression="zip"
    )
    
    # Bind module name
    return logger.bind(module=name, trace_id="N/A")


def with_trace_id(logger_instance, trace_id: str):
    """
    Bind trace_id to logger for correlation
    
    Args:
        logger_instance: Logger instance
        trace_id: Correlation ID
    
    Returns:
        Logger with trace_id bound
    """
    return logger_instance.bind(trace_id=trace_id)
