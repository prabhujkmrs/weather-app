from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.api.chat import router as chat_router
from app.infra.logging import get_logger
from app.infra.exceptions import (
    BaseException,
    WeatherServiceException,
    ChatServiceException,
    LLMServiceException,
    ResourceNotFoundException,
    ValidationException
)

# Initialize logger
logger = get_logger(__name__)

# Create FastAPI app
app = FastAPI(title="Weather App", description="A simple weather chat API", version="1.0.0")

# Router for chat endpoints
app.include_router(chat_router, prefix="/api/v1")

# Root endpoint for health check
@app.get("/")
async def root():
    return {"message": "Welcome to the weather chat app!"}

# Exception handlers for centralized error handling
def create_error_response(exception: BaseException) -> dict:
    response = {
        "error_code": exception.error_code,
        "message": exception.message,
    }
    
    if exception.details and exception.http_status_code == 400:
        response["details"] = exception.details
    
    return response


@app.exception_handler(ValidationException)
async def validation_error_handler(request: Request, exc: ValidationException):
    """Handle validation errors (400)."""
    logger.warning(
        f"Validation error: {exc.message}",
        extra={"error_code": exc.error_code, "details": exc.details}
    )
    return JSONResponse(
        status_code=exc.http_status_code,
        content=create_error_response(exc)
    )


@app.exception_handler(ResourceNotFoundException)
async def resource_not_found_handler(request: Request, exc: ResourceNotFoundException):
    """Handle resource not found errors (404)."""
    logger.warning(
        f"Resource not found: {exc.message}",
        extra={"error_code": exc.error_code}
    )
    return JSONResponse(
        status_code=exc.http_status_code,
        content=create_error_response(exc)
    )


@app.exception_handler(WeatherServiceException)
async def weather_service_error_handler(request: Request, exc: WeatherServiceException):
    """Handle weather service errors (503)."""
    logger.error(
        f"Weather service error: {exc.message}",
        extra={"error_code": exc.error_code, "details": exc.details}
    )
    return JSONResponse(
        status_code=exc.http_status_code,
        content=create_error_response(exc)
    )


@app.exception_handler(ChatServiceException)
async def chat_service_error_handler(request: Request, exc: ChatServiceException):
    """Handle chat service errors (503)."""
    logger.error(
        f"Chat service error: {exc.message}",
        extra={"error_code": exc.error_code, "details": exc.details}
    )
    return JSONResponse(
        status_code=exc.http_status_code,
        content=create_error_response(exc)
    )


@app.exception_handler(LLMServiceException)
async def llm_service_error_handler(request: Request, exc: LLMServiceException):
    """Handle LLM service errors (503)."""
    logger.error(
        f"LLM service error: {exc.message}",
        extra={"error_code": exc.error_code, "details": exc.details}
    )
    return JSONResponse(
        status_code=exc.http_status_code,
        content=create_error_response(exc)
    )


@app.exception_handler(BaseException)
async def app_exception_handler(request: Request, exc: BaseException):
    """Handle any other BaseException (fallback)."""
    logger.error(
        f"Application exception: {exc.message}",
        extra={"error_code": exc.error_code, "details": exc.details}
    )
    return JSONResponse(
        status_code=exc.http_status_code,
        content=create_error_response(exc)
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Catch-all handler for unexpected exceptions.
    Logs full stacktrace and returns generic 500 error to client.
    """
    # Log the unexpected exception with full stacktrace
    logger.exception(
        f"Unexpected error: {str(exc)}",
        extra={
            "error_code": "INTERNAL_SERVER_ERROR",
            "request_path": request.url.path,
            "request_method": request.method,
        }
    )
    
    # Return generic error to client (no details exposed)
    return JSONResponse(
        status_code=500,
        content={
            "error_code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred. Please try again later.",
        }
    )

