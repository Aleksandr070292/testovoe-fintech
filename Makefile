# Makefile для fintech payout сервиса

# Переменные
PROJECT_NAME = fintech_payout_service
PYTHON = python3
POETRY = poetry
MANAGE = $(POETRY) run python manage.py
TEST_FLAGS = --tb=short -v

# Цвета для вывода
RED = \033[0;31m
GREEN = \033[0;32m
YELLOW = \033[1;33m
NC = \033[0m # No Color

.PHONY: help install migrate run tests test coverage shell clean logs celery-worker celery-beat

help:
	@echo "$(GREEN)=== Fintech Payout Service Commands ===$(NC)"
	@echo "$(YELLOW)install$(NC)      - Установка зависимостей"
	@echo "$(YELLOW)migrate$(NC)     - Применение миграций"
	@echo "$(YELLOW)run$(NC)         - Запуск сервера разработки"
	@echo "$(YELLOW)tests$(NC)       - Запуск всех тестов"
	@echo "$(YELLOW)test$(NC)        - Запуск тестов с подробным выводом"
	@echo "$(YELLOW)coverage$(NC)    - Запуск тестов с покрытием"
	@echo "$(YELLOW)shell$(NC)       - Django shell"
	@echo "$(YELLOW)logs$(NC)        - Просмотр логов"
	@echo "$(YELLOW)celery-worker$(NC) - Запуск Celery worker"
	@echo "$(YELLOW)celery-beat$(NC)   - Запуск Celery beat"
	@echo "$(YELLOW)clean$(NC)       - Очистка кэша и временных файлов"
	@echo "$(YELLOW)docker-up$(NC)   - Запуск через Docker Compose"
	@echo "$(YELLOW)docker-down$(NC) - Остановка Docker Compose"

install:
	@echo "$(GREEN)Установка зависимостей...$(NC)"
	$(POETRY) install
	@echo "$(GREEN)Создание .env файла...$(NC)"
	cp .env.example .env 2>/dev/null || echo "$(YELLOW).env.example не найден, создайте .env вручную$(NC)"

migrate:
	@echo "$(GREEN)Применение миграций...$(NC)"
	$(MANAGE) makemigrations
	$(MANAGE) migrate

run:
	@echo "$(GREEN)Запуск сервера разработки...$(NC)"
	$(MANAGE) runserver 0.0.0.0:8000

tests:
	@echo "$(GREEN)Запуск тестов...$(NC)"
	$(POETRY) run pytest payouts/tests/ $(TEST_FLAGS)

test:
	@echo "$(GREEN)Запуск тестов с подробным выводом...$(NC)"
	$(POETRY) run pytest payouts/tests/ -v --tb=long

coverage:
	@echo "$(GREEN)Запуск тестов с покрытием...$(NC)"
	$(POETRY) run pytest payouts/tests/ --cov=payouts --cov-report=html --cov-report=term

shell:
	@echo "$(GREEN)Запуск Django shell...$(NC)"
	$(MANAGE) shell

logs:
	@echo "$(GREEN)Просмотр логов...$(NC)"
	tail -f logs/django.log 2>/dev/null || echo "$(YELLOW)Лог файл не найден$(NC)"

celery-worker:
	@echo "$(GREEN)Запуск Celery worker...$(NC)"
	$(POETRY) run celery -A config.celery worker --loglevel=info

celery-beat:
	@echo "$(GREEN)Запуск Celery beat...$(NC)"
	$(POETRY) run celery -A config.celery beat --loglevel=info

clean:
	@echo "$(GREEN)Очистка кэша и временных файлов...$(NC)"
	find . -type d -name "__pycache__" -delete
	find . -type d -name ".pytest_cache" -delete
	rm -rf htmlcov/
	rm -rf .coverage
	$(MANAGE) collectstatic --noinput --clear

# Docker команды
docker-up:
	@echo "$(GREEN)Запуск через Docker Compose...$(NC)"
	docker-compose up -d

docker-down:
	@echo "$(GREEN)Остановка Docker Compose...$(NC)"
	docker-compose down

docker-logs:
	@echo "$(GREEN)Просмотр логов Docker...$(NC)"
	docker-compose logs -f

docker-test:
	@echo "$(GREEN)Запуск тестов в Docker...$(NC)"
	docker-compose run --rm web $(POETRY) run pytest payouts/tests/

# Продакшн команды
collectstatic:
	@echo "$(GREEN)Сбор статических файлов...$(NC)"
	$(MANAGE) collectstatic --noinput

createsuperuser:
	@echo "$(GREEN)Создание суперпользователя...$(NC)"
	$(MANAGE) createsuperuser

check:
	@echo "$(GREEN)Проверка конфигурации...$(NC)"
	$(MANAGE) check --deploy

# Команда по умолчанию
.DEFAULT_GOAL := help