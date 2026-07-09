import logging
import sys
from logging.handlers import RotatingFileHandler
import os

# Create base logger
logger = logging.getLogger("app")


def setup_logging():
    """
    Configures application-wide logging formats and outputs.
    Logs to stdout and to a rotating log file in the backend directory.
    """
    log_format = logging.Formatter(
        "[%(asctime)s] %(levelname)s [%(name)s:%(filename)s:%(lineno)d] - %(message)s"
    )
    
    # Configure console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(log_format)
    console_handler.setLevel(logging.INFO)
    
    # Configure rotating file handler
    log_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    file_path = os.path.join(log_dir, "app.log")
    
    file_handler = RotatingFileHandler(
        file_path, 
        maxBytes=10485760,  # 10MB
        backupCount=5,
        encoding="utf-8"
    )
    file_handler.setFormatter(log_format)
    file_handler.setLevel(logging.INFO)
    
    # Get root logger and add handlers
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # Clear existing handlers to prevent duplicates
    if root_logger.handlers:
        root_logger.handlers.clear()
        
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    
    # Quiet down some overly verbose third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("jose").setLevel(logging.WARNING)
    
    logger.info("Application logging configured successfully.")
