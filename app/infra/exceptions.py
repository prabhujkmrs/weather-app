class AppException(Exception):
    """
    Base exception class for all application exceptions.
    
    All custom exceptions should inherit from this class
    """
    
    def __init__(
        self,
        message: str,
        error_code: str,
        http_status_code: int,
        details: str | None = None
    ):
        """
        Initialize the exception.
        """
        self.message = message
        self.error_code = error_code
        self.http_status_code = http_status_code
        self.details = details
        super().__init__(self.message)


class ValidationException(AppException):
    def __init__(self, message: str, details: str | None = None):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            http_status_code=400,
            details=details
        )


class ResourceNotFoundException(AppException):
    def __init__(self, message: str, resource_type: str = "Resource", details: str | None = None):
        super().__init__(
            message=message or f"{resource_type} not found",
            error_code="RESOURCE_NOT_FOUND",
            http_status_code=404,
            details=details
        )


class WeatherServiceException(AppException):
    def __init__(self, message: str, details: str | None = None):
        super().__init__(
            message=message,
            error_code="WEATHER_SERVICE_ERROR",
            http_status_code=503,
            details=details
        )


class ChatServiceException(AppException):
    def __init__(self, message: str, details: str | None = None):
        super().__init__(
            message=message,
            error_code="CHAT_SERVICE_ERROR",
            http_status_code=503,
            details=details
        )


class LLMServiceException(AppException):
    def __init__(self, message: str, details: str | None = None):
        super().__init__(
            message=message,
            error_code="LLM_SERVICE_ERROR",
            http_status_code=503,
            details=details
        )


class InternalServerException(AppException):
    def __init__(self, message: str = "Internal server error", details: str | None = None):
        super().__init__(
            message=message,
            error_code="INTERNAL_SERVER_ERROR",
            http_status_code=500,
            details=details
        )
