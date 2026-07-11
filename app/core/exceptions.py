class AppException(Exception):
    status_code = 500
    detail = "Internal server error"

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.detail
        super().__init__(self.detail)


class BrandNotFoundException(AppException):
    status_code = 404
    detail = "Brand not found"


class EventNotFoundException(AppException):
    status_code = 404
    detail = "Event not found"


class OpportunityNotFoundException(AppException):
    status_code = 404
    detail = "Opportunity not found"


class UnauthorizedException(AppException):
    status_code = 401
    detail = "Unauthorized"


class ForbiddenException(AppException):
    status_code = 403
    detail = "Forbidden"


class EmailAlreadyRegisteredException(AppException):
    status_code = 409
    detail = "Email already registered"


class AIEngineException(AppException):
    status_code = 502
    detail = "AI engine error"


class LLMProviderExhaustedException(AIEngineException):
    status_code = 503
    detail = "Both Groq and Mistral providers failed"
