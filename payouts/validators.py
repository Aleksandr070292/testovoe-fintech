from decimal import Decimal
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


def validate_positive_amount(value):
    """Валидация положительной суммы выплаты"""
    if value <= 0:
        raise ValidationError(_("Amount must be positive"))
    if value > Decimal("1000000"):
        raise ValidationError(_("Amount exceeds maximum limit of 1,000,000"))


def validate_beneficiary_details(value):
    """Валидация реквизитов получателя"""
    if len(value.strip()) < 5:
        raise ValidationError(_("Beneficiary details must be at least 5 characters long"))
    if len(value) > 500:
        raise ValidationError(_("Beneficiary details too long"))


def validate_currency_supported(currency):
    """Валидация поддерживаемой валюты"""
    from .enums import Currency
    
    if currency not in [c.value for c in Currency]:
        raise ValidationError(_(f"Currency {currency} is not supported"))