# Fintech Payout Service

Профессиональный сервис для управления заявками на выплату средств с асинхронной обработкой через Celery.

## Архитектура

### Технологический стек
- **Python 3.11** с Poetry для управления зависимостями
- **Django 4.2** + **Django REST Framework** для API
- **Celery 5.3** с Redis для асинхронных задач
- **PostgreSQL 15** для хранения данных
- **Docker** и **Docker Compose** для контейнеризации
- **Gunicorn** + **Nginx** для продакшена

### Структура проекта
```
fintech-payout-service/
├── config/                 # Конфигурация Django
│   ├── settings.py        # Настройки приложения
│   ├── urls.py           # URL маршруты
│   └── celery.py         # Конфигурация Celery
├── payouts/              # Основное приложение
│   ├── models.py         # Модели данных
│   ├── views.py          # API ViewSets
│   ├── serializers/      # Сериализаторы DRF
│   ├── tasks.py          # Celery задачи
│   ├── enums.py          # Перечисления
│   ├── validators.py     # Валидаторы
│   ├── exceptions.py     # Обработчики исключений
│   └── tests/            # Тесты
├── docker-compose.yml    # Docker Compose конфигурация
├── Dockerfile           # Dockerfile для приложения
├── nginx.conf           # Конфигурация Nginx
├── Makefile             # Автоматизация команд
└── pyproject.toml       # Зависимости Poetry
```

## Быстрый старт

### Вариант 1: Локальная разработка

1. **Установка зависимостей:**
```bash
make install
```

2. **Настройка базы данных:**
```bash
make migrate
```

3. **Запуск Redis (отдельно):**
```bash
# Установите Redis локально или используйте Docker
docker run -d -p 6379:6379 redis:7-alpine
```

4. **Запуск Celery worker:**
```bash
make celery-worker
```

5. **Запуск сервера разработки:**
```bash
make run
```

### Вариант 2: Docker Compose (рекомендуется)

```bash
# Полный запуск всех сервисов
make docker-up

# Просмотр логов
make docker-logs

# Остановка
make docker-down
```

## API Endpoints

### Основные эндпоинты:
- `GET /api/payouts/` - список заявок
- `POST /api/payouts/` - создание заявки
- `GET /api/payouts/{id}/` - получение заявки
- `PATCH /api/payouts/{id}/` - обновление заявки
- `DELETE /api/payouts/{id}/` - удаление заявки

### Дополнительные действия:
- `POST /api/payouts/{id}/cancel/` - отмена заявки
- `POST /api/payouts/{id}/retry/` - повторная обработка
- `GET /api/payouts/stats/` - статистика

### Swagger документация:
- `GET /api/docs/` - интерактивная документация API

## Модель данных

### Заявка на выплату (Payout)
```python
{
    "id": 1,
    "amount": "1000.50",
    "currency": "USD",
    "beneficiary_details": "Bank account details...",
    "status": "created",
    "description": "Payment for services",
    "created_at": "2024-01-14T10:00:00Z",
    "updated_at": "2024-01-14T10:00:00Z"
}
```

### Поддерживаемые статусы:
- `created` - создана
- `processing` - в обработке
- `approved` - одобрена
- `rejected` - отклонена
- `completed` - выполнена
- `failed` - ошибка
- `cancelled` - отменена

### Поддерживаемые валюты:
- USD, EUR, RUB, GBP

## Конфигурация

### Переменные окружения (.env):
```bash
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=postgres://user:pass@localhost:5432/dbname
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/0
SECRET_KEY=your-secret-key
```

## Тестирование

```bash
# Запуск всех тестов
make tests

# Запуск с подробным выводом
make test

# Запуск с покрытием кода
make coverage

# Тесты в Docker
make docker-test
```

## Makefile команды

| Команда | Описание |
|---------|----------|
| `make install` | Установка зависимостей |
| `make migrate` | Применение миграций |
| `make run` | Запуск dev сервера |
| `make tests` | Запуск тестов |
| `make celery-worker` | Запуск Celery worker |
| `make docker-up` | Запуск через Docker |
| `make clean` | Очистка кэша |

## Деплой в продакшен

### 1. Подготовка сервера:
```bash
# Установка Docker и Docker Compose
sudo apt update
sudo apt install docker.io docker-compose

# Добавление пользователя в группу docker
sudo usermod -aG docker $USER
```

### 2. Конфигурация:
```bash
# Создание .env файла с продакшен настройками
cp .env.example .env
# Измените SECRET_KEY и другие параметры
```

### 3. Запуск:
```bash
# Сборка и запуск
docker-compose up -d --build

# Проверка статуса
docker-compose ps
```

### 4. Настройка reverse proxy (nginx/apache):
Конфигурация уже включена в docker-compose.yml

### 5. Мониторинг:
```bash
# Просмотр логов
docker-compose logs -f

# Масштабирование worker'ов
docker-compose up -d --scale worker=3
```

## Безопасность

### Реализованные меры:
- Валидация всех входных данных
- Защита от SQL-инъекций (ORM)
- CSRF защита
- Rate limiting (на уровне nginx)
- Логирование всех операций
- Проверка переходов статусов
- Ограничение доступа к изменению статусов

### Рекомендации для продакшена:
- Использовать HTTPS (Let's Encrypt)
- Настроить backup базы данных
- Включить мониторинг (Prometheus + Grafana)
- Настроить alerting
- Регулярные security audit'ы

## Мониторинг и логирование

### Логирование:
- Structured logging через structlog
- Разделение по уровням (INFO, ERROR, DEBUG)
- Логирование всех API вызовов

### Метрики:
- Количество заявок по статусам
- Время обработки заявок
- Производительность Celery задач

## Расширение функционала

### Возможные улучшения:
- Интеграция с платежными системами
- Webhook для уведомлений
- Multi-currency support с конвертацией
- Role-based access control
- Audit trail для всех изменений
- Export в Excel/CSV


### Troubleshooting:
```bash
# Проверка подключения к базе
make shell
>>> from django.db import connection
>>> connection.ensure_connection()

# Проверка Celery
make celery-worker
# В другом терминале:
make shell
>>> from payouts.tasks import process_payout
>>> process_payout.delay(1)
```

---
