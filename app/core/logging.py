
# Makes every log message in the app come as JSON in the terminal, with one setup for all file

import logging
from pythonjsonlogger import jsonlogger

# Setup logging function
def setup_logging(level=logging.INFO):
    # Create a logger
    logger = logging.getLogger()
    # Set the level
    logger.setLevel(level)
    # Create a handler
    logHandler = logging.StreamHandler()
    # Create a Json formatter
    formatter = jsonlogger.JsonFormatter()
    # Set the formatter
    logHandler.setFormatter(formatter)
    # Add the handler to the logger
    logger.addHandler(logHandler)