"""JSON encoding keeps user-controlled text from corrupting structured log records."""
import json
import logging
from datetime import datetime, timezone

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        result = {"timestamp": datetime.now(timezone.utc).isoformat(), "level": record.levelname,
            "service": "uniride-backend", "module": record.name, "message": record.getMessage(),
            "trace_id": getattr(record, "trace_id", None)}
        if record.exc_info:
            result["exception"] = self.formatException(record.exc_info)
        return json.dumps(result, ensure_ascii=False)

