"""
结构化日志工具。
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any

from core.config import get_settings


class JsonFormatter(logging.Formatter):
    """JSON 行日志格式化器。"""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "service": get_settings().app.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "extra_fields") and isinstance(record.extra_fields, dict):
            payload.update(record.extra_fields)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def setup_logging() -> None:
    """按配置初始化根日志器。"""
    settings = get_settings()
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(getattr(logging, settings.logging.level.upper(), logging.INFO))

    handler = logging.StreamHandler(sys.stdout)
    if settings.logging.json_format:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(name)s - %(message)s")
        )
    root.addHandler(handler)


def log_event(logger: logging.Logger, event: str, **fields: Any) -> None:
    """
    记录带结构化字段的事件日志。
    """
    record = logger.makeRecord(
        logger.name,
        logging.INFO,
        "(unknown)",
        0,
        event,
        (),
        None,
    )
    record.extra_fields = {"event": event, **fields}
    logger.handle(record)
