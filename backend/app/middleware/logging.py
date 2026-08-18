"""
FastAPI middleware for structured JSON logging and request tracing.
"""

import logging
import json
import time
import uuid
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


class JSONLogFormatter(logging.Formatter):
    """Format logs as JSON for log aggregators."""
    
    def format(self, record: logging.LogRecord) -> str:
        log_obj = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        
        # Add extra fields if present
        if hasattr(record, "request_id"):
            log_obj["request_id"] = record.request_id
        if hasattr(record, "client_ip"):
            log_obj["client_ip"] = record.client_ip
        if hasattr(record, "path"):
            log_obj["path"] = record.path
            
        # Add exception info if present
        if record.exc_info:
            log_obj["exc_info"] = self.formatException(record.exc_info)
            
        return json.dumps(log_obj)


def setup_logging(is_production: bool = False):
    """Configure python logging globally."""
    root_logger = logging.getLogger()
    
    # Clear existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
        
    handler = logging.StreamHandler()
    
    if is_production:
        handler.setFormatter(JSONLogFormatter())
        root_logger.setLevel(logging.INFO)
    else:
        # standard readable format for dev
        formatter = logging.Formatter(
            "%(asctime)s %(levelname)s [%(name)s] %(message)s"
        )
        handler.setFormatter(formatter)
        root_logger.setLevel(logging.DEBUG)
        
    # Silence noisy loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)
    
    root_logger.addHandler(handler)


class StructuredLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware to log every HTTP request/response with timing and a Request ID."""
    
    def __init__(self, app):
        super().__init__(app)
        self.logger = logging.getLogger("api.access")

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Ignore health checks for log noise
        if request.url.path == "/health":
            return await call_next(request)

        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        client_ip = request.client.host if request.client else "unknown"
        
        start_time = time.time()
        
        try:
            response = await call_next(request)
            process_time_ms = int((time.time() - start_time) * 1000)
            
            # Log successful/handled response
            log_extras = {
                "request_id": request_id,
                "client_ip": client_ip,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": process_time_ms,
            }
            
            # Use INFO for 2xx/3xx, WARNING for 4xx, ERROR for 5xx
            level = logging.INFO
            if response.status_code >= 500:
                level = logging.ERROR
            elif response.status_code >= 400:
                level = logging.WARNING
                
            self.logger.log(
                level,
                f"{request.method} {request.url.path} {response.status_code} {process_time_ms}ms",
                extra=log_extras
            )
            
            response.headers["X-Request-ID"] = request_id
            return response
            
        except Exception as e:
            process_time_ms = int((time.time() - start_time) * 1000)
            log_extras = {
                "request_id": request_id,
                "client_ip": client_ip,
                "method": request.method,
                "path": request.url.path,
                "status_code": 500,
                "duration_ms": process_time_ms,
            }
            self.logger.error(
                f"Unhandled exception: {str(e)}", 
                exc_info=True, 
                extra=log_extras
            )
            raise
