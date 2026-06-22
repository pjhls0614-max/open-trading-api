"""
logger.py
로깅 설정 - 콘솔 + 파일 동시 출력
"""

import logging
import sys
from pathlib import Path


def setup_logger(name: str = "trader", log_file: str = "trader.log") -> logging.Logger:
    """로거를 설정하고 반환합니다."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    if logger.handlers:
        return logger  # 중복 핸들러 방지

    fmt = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 콘솔 핸들러
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.INFO)
    console.setFormatter(fmt)

    # 파일 핸들러
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(fmt)

    logger.addHandler(console)
    logger.addHandler(file_handler)

    return logger


# 모듈 레벨 기본 로거
log = setup_logger()
