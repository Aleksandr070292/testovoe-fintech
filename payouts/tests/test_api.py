import pytest
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from decimal import Decimal
from unittest.mock import patch

from payouts.models import Payout
from payouts.enums import PayoutStatus, Currency


@pytest.mark.django_db
class TestPayoutAPI(APITestCase):
    """Тесты API эндпоинтов"""

    def setUp(self):
        self.payout_data = {
            "amount": "1000.50",
            "currency": "USD",
            "beneficiary_details": "Test beneficiary bank account details",
            "description": "Test payout for services"
        }

    @patch('payouts.views.process_payout.delay')
    def test_create_payout(self, mock_process_task):
        """Тест создания заявки через API"""
        url = reverse('payout-list')
        response = self.client.post(url, self.payout_data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Payout.objects.count(), 1)
        
        payout = Payout.objects.first()
        self.assertEqual(payout.amount, Decimal("1000.50"))
        self.assertEqual(payout.status, PayoutStatus.CREATED.value)
        
        # Проверяем вызов Celery задачи
        mock_process_task.assert_called_once_with(payout.id)

    def test_get_payout_list(self):
        """Тест получения списка заявок"""
        # Создаем несколько заявок
        for i in range(3):
            Payout.objects.create(
                amount=Decimal(f"{1000 + i * 100}.00"),
                currency=Currency.USD.value,
                beneficiary_details=f"Beneficiary {i}",
                description=f"Test payout {i}"
            )
        
        url = reverse('payout-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 3)

    def test_get_single_payout(self):
        """Тест получения конкретной заявки"""
        payout = Payout.objects.create(**self.payout_data)
        url = reverse('payout-detail', kwargs={'pk': payout.id})
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], payout.id)

    def test_update_payout_status(self):
        """Тест частичного обновления заявки"""
        payout = Payout.objects.create(**self.payout_data)
        url = reverse('payout-detail', kwargs={'pk': payout.id})
        
        update_data = {"description": "Updated description"}
        response = self.client.patch(url, update_data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        payout.refresh_from_db()
        self.assertEqual(payout.description, "Updated description")

    def test_delete_payout(self):
        """Тест удаления заявки"""
        payout = Payout.objects.create(**self.payout_data)
        url = reverse('payout-detail', kwargs={'pk': payout.id})
        response = self.client.delete(url)
        
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Payout.objects.count(), 0)

    def test_filter_payouts_by_status(self):
        """Тест фильтрации по статусу"""
        # Создаем заявки с разными статусами
        Payout.objects.create(**self.payout_data)  # CREATED
        Payout.objects.create(
            amount=Decimal("2000.00"),
            currency=Currency.EUR.value,
            beneficiary_details="Another beneficiary",
            status=PayoutStatus.COMPLETED.value
        )
        
        url = reverse('payout-list')
        response = self.client.get(url, {'status': PayoutStatus.CREATED.value})
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Должна вернуться только одна заявка со статусом CREATED

    def test_invalid_payout_creation(self):
        """Тест создания заявки с неверными данными"""
        invalid_data = self.payout_data.copy()
        invalid_data["amount"] = "-100"  # Неверная сумма
        
        url = reverse('payout-list')
        response = self.client.post(url, invalid_data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('amount', response.data['error']['field_errors'])

    def test_stats_endpoint(self):
        """Тест эндпоинта статистики"""
        # Создаем заявки разных валют
        Payout.objects.create(
            amount=Decimal("1000.00"),
            currency=Currency.USD.value,
            beneficiary_details="USD beneficiary"
        )
        Payout.objects.create(
            amount=Decimal("500.00"),
            currency=Currency.EUR.value,
            beneficiary_details="EUR beneficiary"
        )
        
        url = reverse('payout-stats')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('total_count', response.data)
        self.assertIn('total_amount', response.data)
        self.assertIn('by_status', response.data)
        self.assertIn('by_currency', response.data)