from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.db.models import Count, Sum
from decimal import Decimal

from .models import Payout
from .serializers import PayoutSerializer, PayoutCreateSerializer, PayoutUpdateSerializer, PayoutListSerializer, PayoutStatsSerializer
from .tasks import process_payout
from .enums import PayoutStatus, Currency


class PayoutViewSet(viewsets.ModelViewSet):
    """
    API для работы с заявками на выплату
    """
    
    queryset = Payout.objects.all()
    serializer_class = PayoutSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["status", "currency", "created_by"]
    search_fields = ["beneficiary_details", "description"]
    ordering_fields = ["created_at", "updated_at", "amount"]
    ordering = ["-created_at"]

    def get_serializer_class(self):
        """Какой сериализатор использовать"""
        if self.action == "create":
            return PayoutCreateSerializer
        elif self.action in ["update", "partial_update"]:
            return PayoutUpdateSerializer
        elif self.action == "list":
            return PayoutListSerializer
        return PayoutSerializer

    def create(self, request, *args, **kwargs):
        """Создаем новую заявку на выплату"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Сохраняем в базу
        payout = serializer.save()
        
        # Отправляем на обработку в фон
        process_payout.delay(payout.id)
        
        # Возвращаем созданную заявку
        response_serializer = PayoutSerializer(payout)
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
            headers=self.get_success_headers(serializer.data)
        )

    def partial_update(self, request, *args, **kwargs):
        """Частичное обновление заявки"""
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        
        # Проверяем возможность изменения статуса
        if "status" in serializer.validated_data:
            new_status = serializer.validated_data["status"]
            self._validate_status_change(instance, new_status)
        
        payout = serializer.save()
        response_serializer = PayoutSerializer(payout)
        return Response(response_serializer.data)

    def destroy(self, request, *args, **kwargs):
        """Удаление заявки"""
        instance = self.get_object()
        
        # Проверяем возможность удаления
        if not instance.can_be_cancelled:
            return Response(
                {"error": "Cannot delete payout in current status"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["get"])
    def stats(self, request):
        """Получение статистики по заявкам"""
        # Общая статистика
        total_count = self.queryset.count()
        total_amount = self.queryset.aggregate(total=Sum('amount'))['total'] or Decimal('0')
        
        # По статусам
        by_status = dict(
            self.queryset.values('status')
            .annotate(count=Count('id'))
            .values_list('status', 'count')
        )
        
        # По валютам
        by_currency = dict(
            self.queryset.values('currency')
            .annotate(total=Sum('amount'))
            .values_list('currency', 'total')
        )
        
        stats_data = {
            'total_count': total_count,
            'total_amount': total_amount,
            'by_status': by_status,
            'by_currency': {k: v for k, v in by_currency.items()}
        }
        
        serializer = PayoutStatsSerializer(stats_data)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """Отмена заявки"""
        payout = self.get_object()
        
        try:
            payout.cancel()
            serializer = PayoutSerializer(payout)
            return Response(serializer.data)
        except ValueError as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=["post"])
    def retry(self, request, pk=None):
        """Повторная обработка заявки"""
        payout = self.get_object()
        
        # Можно повторно обработать только failed или rejected заявки
        if payout.status not in [PayoutStatus.FAILED.value, PayoutStatus.REJECTED.value]:
            return Response(
                {"error": "Can only retry failed or rejected payouts"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Сбрасываем статус и запускаем обработку
        payout.status = PayoutStatus.CREATED.value
        payout.error_message = None
        payout.save(update_fields=['status', 'error_message', 'updated_at'])
        
        process_payout.delay(payout.id)
        
        serializer = PayoutSerializer(payout)
        return Response(serializer.data)

    def _validate_status_change(self, payout, new_status):
        """Валидация возможности изменения статуса"""
        # Только администраторы могут менять статус вручную
        if not self.request.user.is_staff:
            raise PermissionError("Only administrators can change payout status")
        
        # Проверяем допустимые переходы
        valid_transitions = {
            PayoutStatus.CREATED.value: [PayoutStatus.APPROVED.value, PayoutStatus.REJECTED.value],
            PayoutStatus.APPROVED.value: [PayoutStatus.COMPLETED.value, PayoutStatus.FAILED.value],
        }
        
        current_status = payout.status
        if current_status in valid_transitions:
            if new_status not in valid_transitions[current_status]:
                raise ValueError(f"Нельзя перейти со статуса {current_status} в {new_status}")