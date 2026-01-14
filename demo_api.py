#!/usr/bin/env python
"""
Демонстрационный скрипт для тестирования API
"""

import requests
import json
import time

BASE_URL = "http://localhost:8020/api"

def print_response(response, description):
    """Показываем ответ от сервера"""
    print(f"\n=== {description} ===")
    print(f"Код: {response.status_code}")
    try:
        print(f"Ответ: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    except:
        print(f"Ответ: {response.text}")

def demo_api():
    """Пробуем API в действии"""
    
    print("Тестируем сервис выплат")
    print("=" * 50)
    
    # 1. Создаем заявку
    print("\n Создаем новую заявку")
    payout_data = {
        "amount": "1500.75",
        "currency": "USD",
        "beneficiary_details": "Bank of America, счет: 1234567890, Иван Иванов",
        "description": "Оплата за фриланс услуги"
    }
    
    response = requests.post(f"{BASE_URL}/payouts/", json=payout_data)
    print_response(response, "Создание заявки")
    
    if response.status_code == 201:
        payout_id = response.json()["id"]
        print(f"Создали заявку #{payout_id}")
        
        # 2. Смотрим все заявки
        print("\n Все заявки")
        response = requests.get(f"{BASE_URL}/payouts/")
        print_response(response, "Список заявок")
        
        # 3. Конкретная заявка
        print(f"\n Заявка #{payout_id}")
        response = requests.get(f"{BASE_URL}/payouts/{payout_id}/")
        print_response(response, f"Заявка #{payout_id}")
        
        # 4. Статистика
        print("\n Статистика")
        response = requests.get(f"{BASE_URL}/payouts/stats/")
        print_response(response, "Статистика")
        
        # 5. Асинхронная обработка
        print("\n Обработка в фоне")
        print("Заявка пошла в обработку...")
        print("Статусы: created → processing → approved/completed")
        
        # Ждем и смотрим статус
        time.sleep(3)
        response = requests.get(f"{BASE_URL}/payouts/{payout_id}/")
        if response.status_code == 200:
            status = response.json()["status"]
            print(f"Сейчас статус: {status}")
        
        # 6. Фильтруем по статусу
        print("\n Только новые заявки")
        response = requests.get(f"{BASE_URL}/payouts/?status=created")
        print_response(response, "Новые заявки")
        
        print("\n Готово!")
        print("\n Что еще можно:")
        print("• Документация: http://localhost:8020/api/docs/")
        print("• Админка: http://localhost:8020/admin/")
        print("• Фильтры: ?status=completed&currency=USD")
        print("• Поиск: ?search=Иван")
        print("• Сортировка: ?ordering=-created_at")
        
    else:
        print("Не удалось создать заявку")

if __name__ == "__main__":
    try:
        demo_api()
    except requests.exceptions.ConnectionError:
        print("Сервер не отвечает")
        print("Запусти: python manage.py runserver 0.0.0.0:8020")
    except Exception as e:
        print(f"Что-то пошло не так: {e}")