"""
Интеграционные тесты для Avera EKB Telegram Mini App
Проверяют взаимодействие между компонентами системы
"""

import pytest
import requests
import json
from datetime import datetime, timedelta

# Базовый URL API
BASE_URL = "http://localhost:5000/api"

class TestUserFlowIntegration:
    """Интеграционные тесты пользовательских сценариев"""
    
    def test_complete_user_journey(self):
        """Полный путь пользователя: регистрация → заказ → просмотр"""
        # 1. Инициализация пользователя
        init_data = {
            "telegram_id": 900000,
            "username": "journey_user",
            "first_name": "Journey",
            "last_name": "User"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
        assert response.status_code == 200
        token = response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 2. Просмотр услуг
        response = requests.get(f"{BASE_URL}/services", headers=headers)
        assert response.status_code == 200
        services = response.json()
        assert len(services) > 0
        service_id = services[0]["id"]
        
        # 3. Расчет стоимости
        calc_data = {
            "service_id": service_id,
            "width": 300.0,
            "height": 200.0,
            "quantity": 5,
            "material": "banner"
        }
        
        response = requests.post(f"{BASE_URL}/calculator/calculate", json=calc_data)
        assert response.status_code == 200
        calculation = response.json()
        assert "total_price" in calculation
        assert calculation["total_price"] > 0
        
        # 4. Создание заказа
        order_data = {
            "service_id": service_id,
            "width": 300.0,
            "height": 200.0,
            "quantity": 5,
            "material": "banner",
            "description": "Тестовый заказ полного пути",
            "address": "г. Екатеринбург, ул. Тестовая, 1"
        }
        
        response = requests.post(f"{BASE_URL}/orders", headers=headers, json=order_data)
        assert response.status_code == 201
        order = response.json()
        order_id = order["id"]
        
        # 5. Просмотр созданного заказа
        response = requests.get(f"{BASE_URL}/orders/{order_id}", headers=headers)
        assert response.status_code == 200
        retrieved_order = response.json()
        assert retrieved_order["id"] == order_id
        assert retrieved_order["description"] == order_data["description"]
        
        # 6. Просмотр всех заказов пользователя
        response = requests.get(f"{BASE_URL}/orders", headers=headers)
        assert response.status_code == 200
        orders = response.json()
        assert len(orders) > 0
        assert any(o["id"] == order_id for o in orders)
        
        # 7. Получение профиля
        response = requests.get(f"{BASE_URL}/users/profile", headers=headers)
        assert response.status_code == 200
        profile = response.json()
        assert profile["telegram_id"] == init_data["telegram_id"]
        
        print("\n✓ Полный путь пользователя успешно пройден")
    
    def test_admin_order_management(self):
        """Сценарий управления заказами администратором"""
        # 1. Создаем обычного пользователя и заказ
        user_init = {
            "telegram_id": 910000,
            "username": "regular_user",
            "first_name": "Regular",
            "last_name": "User"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=user_init)
        assert response.status_code == 200
        user_token = response.json()["token"]
        user_headers = {"Authorization": f"Bearer {user_token}"}
        
        # Создаем заказ
        order_data = {
            "service_id": 1,
            "width": 300.0,
            "height": 200.0,
            "quantity": 5,
            "material": "banner",
            "description": "Заказ для теста админа",
            "address": "г. Екатеринбург, ул. Тестовая, 1"
        }
        
        response = requests.post(f"{BASE_URL}/orders", headers=user_headers, json=order_data)
        assert response.status_code == 201
        order_id = response.json()["id"]
        
        # 2. Создаем администратора
        admin_init = {
            "telegram_id": 920000,
            "username": "admin_user",
            "first_name": "Admin",
            "last_name": "User"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=admin_init)
        assert response.status_code == 200
        admin_token = response.json()["token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        
        # 3. Администратор просматривает все заказы
        response = requests.get(f"{BASE_URL}/admin/orders", headers=admin_headers)
        assert response.status_code == 200
        all_orders = response.json()
        assert len(all_orders) > 0
        
        # 4. Администратор обновляет статус заказа
        update_data = {"status": "in_progress"}
        response = requests.put(f"{BASE_URL}/admin/orders/{order_id}", headers=admin_headers, json=update_data)
        assert response.status_code == 200
        updated_order = response.json()
        assert updated_order["status"] == "in_progress"
        
        # 5. Пользователь видит обновленный статус
        response = requests.get(f"{BASE_URL}/orders/{order_id}", headers=user_headers)
        assert response.status_code == 200
        user_order = response.json()
        assert user_order["status"] == "in_progress"
        
        print("\n✓ Сценарий управления заказами администратором успешно пройден")
    
    def test_service_availability_integration(self):
        """Интеграция доступности услуг с заказами"""
        # 1. Создаем пользователя
        init_data = {
            "telegram_id": 930000,
            "username": "service_user",
            "first_name": "Service",
            "last_name": "User"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
        assert response.status_code == 200
        token = response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 2. Получаем доступные услуги
        response = requests.get(f"{BASE_URL}/services", headers=headers)
        assert response.status_code == 200
        services = response.json()
        
        # 3. Проверяем, что каждая доступная услуга может быть использована в заказе
        for service in services[:3]:  # Проверяем первые 3 услуги
            calc_data = {
                "service_id": service["id"],
                "width": 300.0,
                "height": 200.0,
                "quantity": 5,
                "material": "banner"
            }
            
            # Расчет стоимости
            response = requests.post(f"{BASE_URL}/calculator/calculate", json=calc_data)
            assert response.status_code == 200
            
            # Создание заказа
            order_data = {
                "service_id": service["id"],
                "width": 300.0,
                "height": 200.0,
                "quantity": 5,
                "material": "banner",
                "description": f"Тестовый заказ для услуги {service['name']}",
                "address": "г. Екатеринбург, ул. Тестовая, 1"
            }
            
            response = requests.post(f"{BASE_URL}/orders", headers=headers, json=order_data)
            assert response.status_code == 201
        
        print("\n✓ Интеграция доступности услуг успешно проверена")

class TestDataConsistency:
    """Тесты целостности данных"""
    
    def test_order_status_consistency(self):
        """Проверка согласованности статусов заказов"""
        # Создаем пользователя
        init_data = {
            "telegram_id": 940000,
            "username": "status_user",
            "first_name": "Status",
            "last_name": "User"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
        assert response.status_code == 200
        token = response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Создаем заказ
        order_data = {
            "service_id": 1,
            "width": 300.0,
            "height": 200.0,
            "quantity": 5,
            "material": "banner",
            "description": "Тестовый заказ статуса",
            "address": "г. Екатеринбург, ул. Тестовая, 1"
        }
        
        response = requests.post(f"{BASE_URL}/orders", headers=headers, json=order_data)
        assert response.status_code == 201
        order_id = response.json()["id"]
        
        # Проверяем начальный статус
        response = requests.get(f"{BASE_URL}/orders/{order_id}", headers=headers)
        assert response.status_code == 200
        order = response.json()
        initial_status = order["status"]
        
        # Обновляем статус
        new_status = "in_progress"
        update_data = {"status": new_status}
        response = requests.put(f"{BASE_URL}/orders/{order_id}", headers=headers, json=update_data)
        assert response.status_code == 200
        
        # Проверяем, что статус обновился
        response = requests.get(f"{BASE_URL}/orders/{order_id}", headers=headers)
        assert response.status_code == 200
        order = response.json()
        assert order["status"] == new_status
        
        # Проверяем, что статус изменился
        assert order["status"] != initial_status
        
        print("\n✓ Согласованность статусов заказов проверена")
    
    def test_user_data_consistency(self):
        """Проверка согласованности данных пользователя"""
        # Создаем пользователя
        init_data = {
            "telegram_id": 950000,
            "username": "consistency_user",
            "first_name": "Consistency",
            "last_name": "User"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
        assert response.status_code == 200
        token = response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Получаем профиль
        response = requests.get(f"{BASE_URL}/users/profile", headers=headers)
        assert response.status_code == 200
        profile = response.json()
        
        # Проверяем, что данные соответствуют инициализации
        assert profile["telegram_id"] == init_data["telegram_id"]
        assert profile["username"] == init_data["username"]
        assert profile["first_name"] == init_data["first_name"]
        assert profile["last_name"] == init_data["last_name"]
        
        # Создаем несколько заказов
        for i in range(3):
            order_data = {
                "service_id": 1,
                "width": 300.0,
                "height": 200.0,
                "quantity": 5,
                "material": "banner",
                "description": f"Заказ {i} для проверки согласованности",
                "address": "г. Екатеринбург, ул. Тестовая, 1"
            }
            
            response = requests.post(f"{BASE_URL}/orders", headers=headers, json=order_data)
            assert response.status_code == 201
        
        # Проверяем, что все заказы связаны с пользователем
        response = requests.get(f"{BASE_URL}/orders", headers=headers)
        assert response.status_code == 200
        orders = response.json()
        
        for order in orders:
            assert order["user_id"] == profile["id"]
        
        print("\n✓ Согласованность данных пользователя проверена")

class TestErrorHandlingIntegration:
    """Интеграционные тесты обработки ошибок"""
    
    def test_invalid_token_handling(self):
        """Проверка обработки недействительного токена"""
        invalid_headers = {"Authorization": "Bearer invalid_token"}
        
        # Пробуем получить доступ к защищенным ресурсам
        response = requests.get(f"{BASE_URL}/orders", headers=invalid_headers)
        assert response.status_code == 401
        
        response = requests.get(f"{BASE_URL}/users/profile", headers=invalid_headers)
        assert response.status_code == 401
        
        print("\n✓ Обработка недействительного токена проверена")
    
    def test_invalid_order_data_handling(self):
        """Проверка обработки некорректных данных заказа"""
        # Создаем пользователя
        init_data = {
            "telegram_id": 960000,
            "username": "error_user",
            "first_name": "Error",
            "last_name": "User"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
        assert response.status_code == 200
        token = response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Пробуем создать заказ с некорректными данными
        invalid_order_data = {
            "service_id": 999,  # Несуществующий сервис
            "width": -100,  # Отрицательная ширина
            "height": 0,  # Нулевая высота
            "quantity": -5,  # Отрицательное количество
            "material": "invalid_material",  # Неверный материал
            "description": "",  # Пустое описание
            "address": ""  # Пустой адрес
        }
        
        response = requests.post(f"{BASE_URL}/orders", headers=headers, json=invalid_order_data)
        assert response.status_code == 400
        
        print("\n✓ Обработка некорректных данных заказа проверена")
    
    def test_concurrent_order_updates(self):
        """Проверка обработки одновременных обновлений заказа"""
        # Создаем пользователя
        init_data = {
            "telegram_id": 970000,
            "username": "concurrent_user",
            "first_name": "Concurrent",
            "last_name": "User"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
        assert response.status_code == 200
        token = response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Создаем заказ
        order_data = {
            "service_id": 1,
            "width": 300.0,
            "height": 200.0,
            "quantity": 5,
            "material": "banner",
            "description": "Тестовый заказ для конкурентного обновления",
            "address": "г. Екатеринбург, ул. Тестовая, 1"
        }
        
        response = requests.post(f"{BASE_URL}/orders", headers=headers, json=order_data)
        assert response.status_code == 201
        order_id = response.json()["id"]
        
        # Пытаемся одновременно обновить статус
        import concurrent.futures
        
        def update_status(status):
            update_data = {"status": status}
            response = requests.put(f"{BASE_URL}/orders/{order_id}", headers=headers, json=update_data)
            return response.status_code
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            futures = [
                executor.submit(update_status, "in_progress"),
                executor.submit(update_status, "completed"),
                executor.submit(update_status, "cancelled")
            ]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # Проверяем, что хотя бы одно обновление прошло успешно
        assert any(status == 200 for status in results)
        
        # Проверяем финальный статус
        response = requests.get(f"{BASE_URL}/orders/{order_id}", headers=headers)
        assert response.status_code == 200
        order = response.json()
        assert order["status"] in ["in_progress", "completed", "cancelled"]
        
        print("\n✓ Обработка одновременных обновлений проверена")

class TestTelegramIntegration:
    """Тесты интеграции с Telegram"""
    
    def test_telegram_webhook_data(self):
        """Проверка обработки данных от Telegram webhook"""
        # Симулируем данные от Telegram
        telegram_data = {
            "telegram_id": 980000,
            "username": "telegram_user",
            "first_name": "Telegram",
            "last_name": "User",
            "language_code": "ru"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=telegram_data)
        assert response.status_code == 200
        token = response.json()["token"]
        
        # Проверяем, что пользователь создан с правильными данными
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/users/profile", headers=headers)
        assert response.status_code == 200
        profile = response.json()
        
        assert profile["telegram_id"] == telegram_data["telegram_id"]
        assert profile["username"] == telegram_data["username"]
        
        print("\n✓ Обработка данных Telegram webhook проверена")
    
    def test_mini_app_context(self):
        """Проверка контекста Mini App"""
        # Создаем пользователя с данными Mini App
        init_data = {
            "telegram_id": 990000,
            "username": "miniapp_user",
            "first_name": "MiniApp",
            "last_name": "User",
            "platform": "android",  # Платформа пользователя
            "theme_params": {
                "bg_color": "#ffffff",
                "text_color": "#000000"
            }
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
        assert response.status_code == 200
        token = response.json()["token"]
        
        # Проверяем, что пользователь может работать с приложением
        headers = {"Authorization": f"Bearer {token}"}
        
        # Получаем услуги
        response = requests.get(f"{BASE_URL}/services", headers=headers)
        assert response.status_code == 200
        
        # Создаем заказ
        order_data = {
            "service_id": 1,
            "width": 300.0,
            "height": 200.0,
            "quantity": 5,
            "material": "banner",
            "description": "Заказ из Mini App",
            "address": "г. Екатеринбург, ул. Тестовая, 1"
        }
        
        response = requests.post(f"{BASE_URL}/orders", headers=headers, json=order_data)
        assert response.status_code == 201
        
        print("\n✓ Контекст Mini App проверен")

def generate_integration_report():
    """Генерация отчета об интеграционных тестах"""
    print("\n" + "="*60)
    print("ОТЧЕТ ОБ ИНТЕГРАЦИОННЫХ ТЕСТАХ")
    print("="*60)
    print(f"Дата и время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Базовый URL: {BASE_URL}")
    print("="*60)
    
    # Запускаем все интеграционные тесты
    pytest.main([__file__, "-v", "-s", "--tb=short"])
    
    print("\n" + "="*60)
    print("ЗАВЕРШЕНИЕ ИНТЕГРАЦИОННЫХ ТЕСТОВ")
    print("="*60)

if __name__ == "__main__":
    generate_integration_report()
