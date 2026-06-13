import json
import logging
from datetime import UTC, datetime
from typing import Any

from service.app.request_context import request_id_var

_RESERVED_LOG_RECORD_ATTRS = {
    "args",
    "asctime",
    "created",
    "exc_info",
    "exc_text",
    "filename",
    "funcName",
    "levelname",
    "levelno",
    "lineno",
    "module",
    "msecs",
    "message",
    "msg",
    "name",
    "pathname",
    "process",
    "processName",
    "relativeCreated",
    "stack_info",
    "thread",
    "threadName",
}


# JsonFormatter is a custom logging formatter that formats log records as JSON used because it allows for structured logging, making it easier to parse and analyze logs, especially in distributed systems or when using log aggregation tools
class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            # getattr is used to safely get request_id from the log record, falling back to the value in request_id_var if it's not present. This allows log records to include the request_id for tracing even if it's not explicitly passed in the log call.
            "request_id": getattr(record, "request_id", request_id_var.get()),
        }

        # record.__dict__ contains attributes of log record class
        for key, value in record.__dict__.items():
            if key in _RESERVED_LOG_RECORD_ATTRS:
                continue
            if key.startswith("_"):
                continue
            if key not in payload:
                payload[key] = value

        # if the log record contains exception info, format it and include it in the payload
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str)


def configure_logging() -> None:
    # handler outputs log records to the console, and uses JsonFormatter to format the log records as JSON
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    # root_logger is the top-level logger in the logging hierarchy, ensuring that all log messages from any logger in the application will be formatted as JSON and output to the console
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(logging.INFO)

    # Keep noisy framework logs under control.
    logging.getLogger("uvicorn.access").disabled = True
