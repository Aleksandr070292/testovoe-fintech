from celery import shared_task
from django.utils import timezone
import logging
import random
from decimal import Decimal
from .models import Payout
from .enums import PayoutStatus

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_payout(self, payout_id: int):
    """
    Обрабатываем заявку на выплату в фоне
    
    Args:
        payout_id: Номер заявки
    """
    try:
        # Ищем заявку в базе
        payout = Payout.objects.get(id=payout_id)
        
        # Если уже не новая, пропускаем
        if payout.status != PayoutStatus.CREATED.value:
            logger.warning(f"Заявка {payout_id} уже обработана, статус: {payout.status}")
            return f"Заявка {payout_id} уже в работе"
            
        logger.info(f"Начинаем обработку заявки {payout_id}")
        
        # Ставим статус "в обработке"
        payout.status = PayoutStatus.PROCESSING.value
        payout.processing_started_at = timezone.now()
        payout.save(update_fields=['status', 'processing_started_at', 'updated_at'])
        
        # Делаем вид, что проверяем данные (2-5 секунд)
        import time
        processing_time = random.uniform(2, 5)
        time.sleep(processing_time)
        
        # Решаем, что с заявкой делать
        result = random.choices(
            ["approved", "rejected", "failed"],
            weights=[70, 20, 10],  # Чаще одобряем
            k=1
        )[0]
        
        if result == "approved":
            # Одобряем
            payout.status = PayoutStatus.APPROVED.value
            payout.save(update_fields=['status', 'updated_at'])
            
            # Еще немного ждем
            time.sleep(random.uniform(1, 3))
            payout.status = PayoutStatus.COMPLETED.value
            payout.processing_completed_at = timezone.now()
            payout.save(update_fields=['status', 'processing_completed_at', 'updated_at'])
            
            logger.info(f"Заявка {payout_id} успешно выполнена")
            return f"Заявка {payout_id} выполнена"
            
        elif result == "rejected":
            # Отказываем
            payout.status = PayoutStatus.REJECTED.value
            payout.error_message = "Отказано по причине несоответствия"
            payout.processing_completed_at = timezone.now()
            payout.save(update_fields=['status', 'error_message', 'processing_completed_at', 'updated_at'])
            
            logger.info(f"Заявка {payout_id} отклонена")
            return f"Заявка {payout_id} отклонена"
            
        else:  # failed
            # Что-то пошло не так
            payout.status = PayoutStatus.FAILED.value
            payout.error_message = "Ошибка системы при обработке"
            payout.processing_completed_at = timezone.now()
            payout.save(update_fields=['status', 'error_message', 'processing_completed_at', 'updated_at'])
            
            logger.error(f"Заявка {payout_id} упала с ошибкой")
            return f"Заявка {payout_id} упала"
            
    except Payout.DoesNotExist:
        logger.error(f"Заявка {payout_id} не найдена в базе")
        return f"Заявка {payout_id} не существует"
        
    except Exception as exc:
        logger.error(f"Ошибка при обработке заявки {payout_id}: {str(exc)}")
        
        # Пробуем еще раз, если ошибка временная
        if self.request.retries < self.max_retries:
            logger.info(f"Повтор заявки {payout_id}, попытка {self.request.retries + 1}")
            raise self.retry(exc=exc, countdown=60 * (self.request.retries + 1))
        else:
            # Все, сдались
            try:
                payout = Payout.objects.get(id=payout_id)
                payout.status = PayoutStatus.FAILED.value
                payout.error_message = f"Не удалось обработать после {self.max_retries} попыток: {str(exc)}"
                payout.processing_completed_at = timezone.now()
                payout.save(update_fields=['status', 'error_message', 'processing_completed_at', 'updated_at'])
            except Payout.DoesNotExist:
                pass
                
            return f"Заявка {payout_id} провалилась после всех попыток"


@shared_task
def cleanup_old_payouts(days_old: int = 30):
    """
    Задача для очистки старых заявок (для демонстрации периодических задач)
    
    Args:
        days_old: Количество дней для хранения заявок
    """
    from django.utils import timezone
    from datetime import timedelta
    
    cutoff_date = timezone.now() - timedelta(days=days_old)
    old_payouts = Payout.objects.filter(created_at__lt=cutoff_date)
    count = old_payouts.count()
    
    if count > 0:
        old_payouts.delete()
        logger.info(f"Cleaned up {count} old payouts older than {days_old} days")
    
    return f"Cleaned up {count} old payouts"


@shared_task
def generate_payout_statistics():
    """
    Генерация статистики по заявкам (для демонстрации)
    """
    from django.db.models import Count, Sum
    from decimal import Decimal
    
    stats = {}
    
    # Общая статистика
    total_count = Payout.objects.count()
    total_amount = Payout.objects.aggregate(total=Sum('amount'))['total'] or Decimal('0')
    
    # По статусам
    by_status = dict(
        Payout.objects.values('status')
        .annotate(count=Count('id'))
        .values_list('status', 'count')
    )
    
    # По валютам
    by_currency = dict(
        Payout.objects.values('currency')
        .annotate(total=Sum('amount'))
        .values_list('currency', 'total')
    )
    
    stats = {
        'total_count': total_count,
        'total_amount': float(total_amount),
        'by_status': by_status,
        'by_currency': {k: float(v) for k, v in by_currency.items()}
    }
    
    logger.info(f"Generated payout statistics: {stats}")
    return stats