from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class BusinessRuleViolation(APIException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_code = "business_rule_violation"
    default_detail = "Business rule violation."


class ProjectContextRequired(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "project_context_required"
    default_detail = "X-Project-Id header is required for this endpoint."


class ProjectAccessDenied(APIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_code = "project_access_denied"
    default_detail = "You do not have access to this project."


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None

    error_code = getattr(exc, "default_code", "error")
    if hasattr(exc, "get_codes"):
        codes = exc.get_codes()
        if isinstance(codes, str):
            error_code = codes
        elif isinstance(codes, dict) and codes:
            error_code = "validation_error"

    if isinstance(exc.detail, dict) and "detail" not in exc.detail:
        message = "Validation failed."
        details = exc.detail
    elif hasattr(exc, "detail"):
        if isinstance(exc.detail, list):
            message = "; ".join(str(d) for d in exc.detail)
            details = None
        else:
            message = str(exc.detail)
            details = getattr(exc, "details", None)
    else:
        message = str(exc)
        details = None

    response.data = {
        "error": {
            "code": error_code,
            "message": message,
            "details": details,
        }
    }
    return response
