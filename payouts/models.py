from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
from .enums import PayoutStatus, Currency
from .validators import validate_positive_amount, validate_beneficiary_details


class Payout(models.Model):
    """
    Заявка на выплату денег клиенту
    Храним все данные для банковского перевода
    """
    
    # Номер заявки
    id = models.BigAutoField(primary_key=True)
    
    # Сколько платим
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[validate_positive_amount],
        help_text="Сумма перевода"
    )
    
    # В какой валюте
    currency = models.CharField(
        max_length=3,
        choices=Currency.choices(),
        default=Currency.USD.value,
        help_text="Валюта платежа"
    )
    
    # Куда переводим (банковские реквизиты)
    beneficiary_details = models.TextField(
        validators=[validate_beneficiary_details],
        help_text="Банковские данные получателя"
    )
    
    # Где мы с этой заявкой
    status = models.CharField(
        max_length=20,
        choices=PayoutStatus.choices(),
        default=PayoutStatus.CREATED.value,
        db_index=True,
        help_text="Статус обработки заявки"
    )
    
    # Комментарий к платежу
    description = models.TextField(
        blank=True,
        null=True,
        max_length=1000,
        help_text="Назначение платежа или примечание"
    )
    
    # Когда создали
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text="Время создания заявки"
    )
    
    # Когда меняли
    updated_at = models.DateTimeField(
        auto_now=True,
        db_index=True,
        help_text="Время последнего изменения"
    )
    
    # Метаданные для аудита
    created_by = models.CharField(
        max_length=100,
        blank=True,
        help_text="Идентификатор пользователя, создавшего заявку"
    )
    
    processing_started_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Дата начала обработки"
    )
    
    processing_completed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Дата завершения обработки"
    )
    
    error_message = models.TextField(
        blank=True,
        null=True,
        help_text="Сообщение об ошибке, если обработка завершилась неудачей"
    )

    class Meta:
        db_table = "payouts"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["currency", "status"]),
        ]
        verbose_name = "Заявка на выплату"
        verbose_name_plural = "Заявки на выплату"

    def __str__(self):
        return f"Заявка #{self.id}: {self.amount} {self.currency} ({self.status})"

    def clean(self):
        """Проверяем данные перед сохранением"""
        super().clean()
        
        # Проверка состояния переходов
        if hasattr(self, '_loaded_values'):
            old_status = self._loaded_values.get('status')
            if old_status and old_status != self.status:
                self._validate_status_transition(old_status, self.status)

    def _validate_status_transition(self, from_status, to_status):
        """Проверяем, можно ли так менять статусы"""
        valid_transitions = {
            PayoutStatus.CREATED.value: [
                PayoutStatus.PROCESSING.value,
                PayoutStatus.REJECTED.value,
                PayoutStatus.CANCELLED.value
            ],
            PayoutStatus.PROCESSING.value: [
                PayoutStatus.APPROVED.value,
                PayoutStatus.REJECTED.value,
                PayoutStatus.FAILED.value
            ],
            PayoutStatus.APPROVED.value: [
                PayoutStatus.COMPLETED.value,
                PayoutStatus.FAILED.value
            ]
        }
        
        if from_status in valid_transitions:
            if to_status not in valid_transitions[from_status]:
                from django.core.exceptions import ValidationError
                raise ValidationError(f"Invalid status transition from {from_status} to {to_status}")

    def save(self, *args, **kwargs):
        """Сохраняем заявку и запоминаем старые значения"""
        if self.pk:
            # Смотрим, что было раньше, чтобы проверить переход статуса
            try:
                old_instance = self.__class__.objects.get(pk=self.pk)
                self._loaded_values = {
                    'status': old_instance.status,
                }
            except self.__class__.DoesNotExist:
                pass
        
        super().save(*args, **kwargs)

    @property
    def is_processing(self):
        """В работе или нет"""
        return self.status == PayoutStatus.PROCESSING.value

    @property
    def is_completed(self):
        """Успешно прошла или нет"""
        return self.status == PayoutStatus.COMPLETED.value

    @property
    def can_be_cancelled(self):
        """Можно ли отменить эту заявку"""
        return self.status in [
            PayoutStatus.CREATED.value,
            PayoutStatus.PROCESSING.value
        ]

    def cancel(self):
        """Отменяем заявку"""
        if not self.can_be_cancelled:
            raise ValueError("Нельзя отменить заявку в этом статусе")
        self.status = PayoutStatus.CANCELLED.value
        self.save(update_fields=['status', 'updated_at'])