import pytest
from django.test import TestCase
from django.utils import timezone
from decimal import Decimal
from unittest.mock import patch, MagicMock

from payouts.models import Payout
from payouts.enums import PayoutStatus, Currency
from payouts.serializers import PayoutSerializer, PayoutCreateSerializer
from payouts.tasks import process_payout


@pytest.mark.django_db
class TestPayoutModel(TestCase):
    """Тесты модели заявки на выплату"""

    def setUp(self):
        self.payout_data = {
            "amount": Decimal("1000.50"),
            "currency": Currency.USD.value,
            "beneficiary_details": "Test beneficiary details for payment",
            "description": "Test payout request"
        }

    def test_create_payout(self):
        """Тест создания заявки"""
        payout = Payout.objects.create(**self.payout_data)
        
        self.assertEqual(payout.amount, Decimal("1000.50"))
        self.assertEqual(payout.currency, Currency.USD.value)
        self.assertEqual(payout.status, PayoutStatus.CREATED.value)
        self.assertTrue(payout.created_at)
        self.assertTrue(payout.updated_at)

    def test_payout_str_representation(self):
        """Тест строкового представления"""
        payout = Payout.objects.create(**self.payout_data)
        expected_str = f"Payout #{payout.id} - 1000.50 USD - created"
        self.assertEqual(str(payout), expected_str)

    def test_validate_positive_amount(self):
        """Тест валидации положительной суммы"""
        # Неверная сумма
        invalid_data = self.payout_data.copy()
        invalid_data["amount"] = Decimal("-100")
        
        with self.assertRaises(Exception):
            Payout.objects.create(**invalid_data)

    def test_status_transitions(self):
        """Тест переходов между статусами"""
        payout = Payout.objects.create(**self.payout_data)
        
        # Корректный переход
        payout.status = PayoutStatus.PROCESSING.value
        payout.save()
        self.assertEqual(payout.status, PayoutStatus.PROCESSING.value)

    def test_can_be_cancelled(self):
        """Тест возможности отмены"""
        payout = Payout.objects.create(**self.payout_data)
        
        # Может быть отменена в статусе CREATED
        self.assertTrue(payout.can_be_cancelled)
        
        # Не может быть отменена в статусе COMPLETED
        payout.status = PayoutStatus.COMPLETED.value
        payout.save()
        self.assertFalse(payout.can_be_cancelled)


@pytest.mark.django_db
class TestPayoutSerializer(TestCase):
    """Тесты сериализаторов"""

    def setUp(self):
        self.valid_data = {
            "amount": "1000.50",
            "currency": "USD",
            "beneficiary_details": "Test beneficiary details",
            "description": "Test description"
        }

    def test_valid_payout_creation(self):
        """Тест валидации корректных данных"""
        serializer = PayoutCreateSerializer(data=self.valid_data)
        self.assertTrue(serializer.is_valid())

    def test_invalid_amount_validation(self):
        """Тест валидации некорректной суммы"""
        invalid_data = self.valid_data.copy()
        invalid_data["amount"] = "-100"
        
        serializer = PayoutCreateSerializer(data=invalid_data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("amount", serializer.errors)

    def test_invalid_currency_validation(self):
        """Тест валидации некорректной валюты"""
        invalid_data = self.valid_data.copy()
        invalid_data["currency"] = "INVALID"
        
        serializer = PayoutCreateSerializer(data=invalid_data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("currency", serializer.errors)

    def test_beneficiary_details_validation(self):
        """Тест валидации реквизитов получателя"""
        invalid_data = self.valid_data.copy()
        invalid_data["beneficiary_details"] = "Short"
        
        serializer = PayoutCreateSerializer(data=invalid_data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("beneficiary_details", serializer.errors)


class TestProcessPayoutTask(TestCase):
    """Тесты Celery задач"""

    @patch('payouts.tasks.Payout.objects.get')
    def test_process_payout_success(self, mock_get):
        """Тест успешной обработки заявки"""
        # Мокируем заявку
        mock_payout = MagicMock()
        mock_payout.status = PayoutStatus.CREATED.value
        mock_get.return_value = mock_payout
        
        # Вызываем задачу
        result = process_payout(1)
        
        # Проверяем, что статус изменился
        self.assertEqual(mock_payout.status, PayoutStatus.PROCESSING.value)
        mock_payout.save.assert_called()

    @patch('payouts.tasks.Payout.objects.get')
    def test_process_payout_not_found(self, mock_get):
        """Тест обработки несуществующей заявки"""
        mock_get.side_effect = Payout.DoesNotExist
        
        result = process_payout(999)
        self.assertIn("not found", result)