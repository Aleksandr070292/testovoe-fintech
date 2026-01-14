from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Кастомный обработчик исключений для API
    """
    # Получаем стандартный ответ DRF
    response = exception_handler(exc, context)

    if response is not None:
        # Логируем ошибку
        logger.error(
            f"API Exception: {exc.__class__.__name__}: {str(exc)}",
            extra={
                "request": context["request"].path,
                "method": context["request"].method,
                "user": str(context["request"].user) if context["request"].user.is_authenticated else "Anonymous"
            }
        )
        
        # Форматируем ответ
        custom_response_data = {
            "error": {
                "code": getattr(exc, "default_code", "unknown_error"),
                "message": response.data.get("detail", str(exc)),
                "status_code": response.status_code
            }
        }
        
        # Добавляем детали валидации если есть
        if isinstance(response.data, dict) and "non_field_errors" in response.data:
            custom_response_data["error"]["details"] = response.data["non_field_errors"]
        elif isinstance(response.data, dict):
            custom_response_data["error"]["field_errors"] = {
                key: value[0] if isinstance(value, list) else value 
                for key, value in response.data.items() 
                if key != "detail"
            }
        
        response.data = custom_response_data

    return response