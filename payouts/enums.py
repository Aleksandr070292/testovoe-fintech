from enum import Enum


class PayoutStatus(Enum):
    """Статусы заявок на выплату"""
    CREATED = "created"           # Создана
    PROCESSING = "processing"     # В обработке
    APPROVED = "approved"         # Одобрена
    REJECTED = "rejected"         # Отклонена
    COMPLETED = "completed"       # Выполнена
    FAILED = "failed"             # Ошибка выполнения
    CANCELLED = "cancelled"       # Отменена

    @classmethod
    def choices(cls):
        return [(item.value, item.name.replace("_", " ").title()) for item in cls]


class Currency(Enum):
    """Поддерживаемые валюты"""
    USD = "USD"
    EUR = "EUR"
    RUB = "RUB"
    GBP = "GBP"

    @classmethod
    def choices(cls):
        return [(item.value, item.value) for item in cls]