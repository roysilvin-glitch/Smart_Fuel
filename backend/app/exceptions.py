"""
Custom exception classes for SmartFuel.

Each exception maps to a specific HTTP status code and carries a user-facing
message that is safe to return in API responses (no stack traces).
"""


class SmartFuelError(Exception):
    """Base exception for all SmartFuel errors."""
    status_code: int = 500
    detail: str = "An internal error occurred."

    def __init__(self, detail: str | None = None):
        self.detail = detail or self.__class__.detail
        super().__init__(self.detail)


class DataSourceUnavailableError(SmartFuelError):
    """All configured data sources are unreachable or returning errors."""
    status_code = 503
    detail = "Fuel price data source is temporarily unavailable. Please try again later."


class InvalidCityError(SmartFuelError):
    """The requested city is not in the supported city list."""
    status_code = 404
    detail = "The specified city is not supported."

    def __init__(self, city: str | None = None):
        msg = f"City '{city}' is not in the supported city list." if city else self.detail
        super().__init__(msg)


class InvalidFuelTypeError(SmartFuelError):
    """The requested fuel type is not valid."""
    status_code = 400
    detail = "Invalid fuel type. Supported types: petrol, diesel, cng."


class ForecastUnavailableError(SmartFuelError):
    """Forecasting service cannot produce a result (e.g. model failure)."""
    status_code = 503
    detail = "Forecast service is temporarily unavailable."


class InsufficientDataError(SmartFuelError):
    """Not enough historical data to perform the requested operation."""
    status_code = 422
    detail = "Insufficient historical data for this operation."

    def __init__(self, detail: str | None = None, required: int | None = None, available: int | None = None):
        if required and available:
            msg = f"Insufficient data: need at least {required} days, but only {available} days available."
        else:
            msg = detail or self.__class__.detail
        super().__init__(msg)


class RateLimitExceededError(SmartFuelError):
    """Per-user rate limit has been exceeded."""
    status_code = 429
    detail = "Rate limit exceeded. Please slow down and try again shortly."


class AuthenticationError(SmartFuelError):
    """Authentication failed (bad credentials, expired token, etc.)."""
    status_code = 401
    detail = "Authentication failed."


class AuthorizationError(SmartFuelError):
    """User lacks the required role/permission."""
    status_code = 403
    detail = "You do not have permission to perform this action."


class ValidationError(SmartFuelError):
    """Data validation failed."""
    status_code = 422
    detail = "Validation failed."
