from rest_framework import serializers
from decimal import Decimal
from .models import Payout
from .enums import PayoutStatus, Currency
from .validators import validate_currency_supported


class PayoutSerializer(serializers.ModelSerializer):
    """Преобразуем заявку в JSON и обратно"""
    
    class Meta:
        model = Payout
        fields = [
            "id",
            "amount",
            "currency",
            "beneficiary_details",
            "status",
            "description",
            "created_at",
            "updated_at",
            "created_by",
            "processing_started_at",
            "processing_completed_at",
            "error_message",
        ]
        read_only_fields = [
            "id",
            "status",
            "created_at",
            "updated_at",
            "processing_started_at",
            "processing_completed_at",
            "error_message",
        ]

    def validate_amount(self, value):
        """Проверяем сумму платежа"""
        if value <= 0:
            raise serializers.ValidationError("Сумма должна быть больше нуля")
        if value > Decimal("1000000"):
            raise serializers.ValidationError("Слишком большая сумма, максимум 1,000,000")
        return value

    def validate_currency(self, value):
        """Проверяем валюту"""
        validate_currency_supported(value)
        return value

    def validate_beneficiary_details(self, value):
        """Проверяем реквизиты получателя"""
        if len(value.strip()) < 5:
            raise serializers.ValidationError("Реквизиты должны быть хотя бы 5 символов")
        if len(value) > 500:
            raise serializers.ValidationError("Слишком длинные реквизиты")
        return value.strip()

    def validate_description(self, value):
        """Проверяем описание"""
        if value and len(value) > 1000:
            raise serializers.ValidationError("Описание слишком длинное")
        return value

    def create(self, validated_data):
        """Создаем новую заявку"""
        # Запоминаем, кто создал заявку
        request = self.context.get("request")
        if request and hasattr(request, "user") and request.user.is_authenticated:
            validated_data["created_by"] = str(request.user.id)
        elif request:
            # Для API запросов сохраняем IP
            validated_data["created_by"] = request.META.get("REMOTE_ADDR", "unknown")
        
        return super().create(validated_data)


class PayoutCreateSerializer(PayoutSerializer):
    """Сериализатор для создания заявок (без read-only полей)"""
    
    class Meta(PayoutSerializer.Meta):
        read_only_fields = [
            "id",
            "status",
            "created_at",
            "updated_at",
            "processing_started_at",
            "processing_completed_at",
            "error_message",
        ]


class PayoutUpdateSerializer(serializers.ModelSerializer):
    """Сериализатор для частичного обновления заявки"""
    
    class Meta:
        model = Payout
        fields = ["status", "description"]
        extra_kwargs = {
            "status": {"required": False},
            "description": {"required": False},
        }

    def validate_status(self, value):
        """Валидация статуса при обновлении"""
        if value not in [status.value for status in PayoutStatus]:
            raise serializers.ValidationError(f"Invalid status: {value}")
        return value

    def validate(self, attrs):
        """Общая валидация"""
        if not attrs:
            raise serializers.ValidationError("At least one field must be provided for update")
        return attrs


class PayoutListSerializer(serializers.ModelSerializer):
    """Упрощенный сериализатор для списка заявок"""
    
    class Meta:
        model = Payout
        fields = [
            "id",
            "amount",
            "currency",
            "status",
            "created_at",
            "updated_at",
        ]


class PayoutStatsSerializer(serializers.Serializer):
    """Сериализатор для статистики по заявкам"""
    
    total_count = serializers.IntegerField()
    total_amount = serializers.DecimalField(max_digits=16, decimal_places=2)
    by_status = serializers.DictField(child=serializers.IntegerField())
    by_currency = serializers.DictField(child=serializers.DecimalField(max_digits=16, decimal_places=2))