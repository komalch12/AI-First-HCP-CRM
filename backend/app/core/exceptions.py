import logging
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("app.exceptions")


def setup_exception_handlers(app: FastAPI):
    """
    Registers global exception hooks with the FastAPI instance.
    Formats errors into standardized JSON API response schemas.
    """
    
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        """Catches HTTPExceptions, e.g. 404, 401, 403."""
        logger.warning(f"HTTP Error {exc.status_code} on {request.url.path}: {exc.detail}")
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
        )
        
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        """Catches Pydantic body validation errors."""
        errors = exc.errors()
        logger.warning(
            f"Validation Error on {request.url.path}: {errors}"
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "detail": "Request body validation failed",
                "errors": [
                    {"field": ".".join(map(str, error["loc"][1:])), "msg": error["msg"], "type": error["type"]}
                    for error in errors
                ]
            },
        )
        
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """Catch-all handler for unhandled code errors."""
        logger.error(
            f"Unhandled server error on {request.url.path}: {str(exc)}",
            exc_info=True
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error. Please contact system administrator."},
        )
