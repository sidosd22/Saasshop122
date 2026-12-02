"""
Frigo Gestion Pro - Logging Module
Implements rotating file handler and structured logging.
"""
import logging
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional
from frigo_gestion_pro.app.config.settings import get_app_config


class SensitiveDataFilter(logging.Filter):
    """Filters out passwords, secret keys and sensitive data from log records."""

    SENSITIVE_KEYS = ["password", "secret", "private_key", "token", "hash"]

    def filter(self, record: logging.LogRecord) -> bool:
        # Inspect the fully formatted message (msg % args), not only the
        # template, so secrets passed as arguments are caught too. Match
        # "key=value", "key: value" and JSON-style "key": forms on word
        # boundaries so ordinary words such as "login" do not trigger.
        try:
            rendered = record.getMessage()
        except Exception:
            rendered = str(record.msg)
        lowered = rendered.lower()
        for key in self.SENSITIVE_KEYS:
            pattern = rf'(\b{key}\b"?\s*[:=])|("{key}")'
            if re.search(pattern, lowered):
                record.msg = "[REDACTED SENSITIVE LOG DATA]"
                record.args = ()
                break
        return True


def setup_logger(name: str = "frigo_gestion_pro", log_level: int = logging.INFO) -> logging.Logger:
    """Configures and returns a rotating logger."""
    config = get_app_config()
    log_file = config.main_log_file

    logger = logging.getLogger(name)
    logger.setLevel(log_level)

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="[%(asctime)s] [%(levelname)s] [%(name)s:%(lineno)d] - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    sensitive_filter = SensitiveDataFilter()

    try:
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=5 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        file_handler.addFilter(sensitive_filter)
        logger.addHandler(file_handler)
    except Exception:
        pass

    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(sensitive_filter)
    logger.addHandler(console_handler)

    return logger


logger = setup_logger()
