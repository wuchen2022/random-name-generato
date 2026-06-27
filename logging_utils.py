#!/usr/bin/env python3
"""日志系统"""

import os
import logging
from config import CONFIG_DIR, LOG_FILE

_logger_initialized = False


def init_logging():
    """初始化日志系统"""
    global _logger_initialized
    if _logger_initialized:
        return
    os.makedirs(CONFIG_DIR, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
        ],
    )
    _logger_initialized = True


def log_info(msg):
    init_logging()
    logging.info(msg)


def log_error(msg):
    init_logging()
    logging.error(msg)
