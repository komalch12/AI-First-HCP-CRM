import time
import logging
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

logger = logging.getLogger("app.http")


class HTTPLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware that intercept all HTTP requests and logs execution details,
    including method, path, response status codes, latencies, and client IP addresses.
    """
    async def dispatch(self, request: Request, call_next) -> Response:
        start_time = time.time()
        
        # Get client IP address helper
        client_host = request.client.host if request.client else "unknown"
        
        try:
            response = await call_next(request)
            process_time = (time.time() - start_time) * 1000  # in ms
            
            logger.info(
                f"IP: {client_host} | {request.method} {request.url.path} | "
                f"Status: {response.status_code} | Latency: {process_time:.2f}ms"
            )
            return response
            
        except Exception as e:
            process_time = (time.time() - start_time) * 1000
            logger.error(
                f"IP: {client_host} | {request.method} {request.url.path} | "
                f"EXCEPTION: {str(e)} | Latency: {process_time:.2f}ms",
                exc_info=True
            )
            raise e
