"""
Интеграционные тесты для Avera EKB Telegram Mini App
Тестируют взаимодействие между компонентами и API
"""

import pytest
import requests
import json
from datetime import datetime, timedelta
from decimal import Decimal

# Базовый URL API
BASE_URL = "http://localhost:5000/api"

class TestIntegrationAuth:
    """Интеграционные тесты для авторизации"""
    
    def test_full_auth_flow(self):
        """Тест полного потока авторизации"""
        # Шаг 1: Инициализация пользователя
        init_data = {
            "telegram_id": 123456789,
            "username": "test_user",
            "first_name": "Test",
            "last_name": "User"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        
        token = data["token"]
        user_id = data["user"]["id"]
        
        # Шаг 2: Получение профиля с токеном
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/auth/profile", headers=headers)
        assert response.status_code == 200
        profile = response.json()
        assert profile["telegram_id"] == 123456789
        
        # Шаг 3: Обновление профиля
        update_data = {
            "phone": "+79001234567",
            "email": "test@example.com"
        }
        response = requests.put(f"{BASE_URL}/auth/profile", headers=headers, json=update_data)
        assert response.status_code == 200
        
        # Шаг 4: Проверка обновленного профиля
        response = requests.get(f"{BASE_URL}/auth/profile", headers=headers)
        assert response.status_code == 200
        profile = response.json()
        assert profile["phone"] == "+79001234567"
        assert profile["email"] == "test@example.com"
    
    def test_invalid_token_flow(self):
        """Тест обработки недействительного токена"""
        headers = {"Authorization": "Bearer invalid_token"}
        response = requests.get(f"{BASE_URL}/auth/profile", headers=headers)
        assert response.status_code == 401

class TestIntegrationOrders:
    """Интеграционные тесты для заказов"""
    
    def test_full_order_flow(self):
        """Тест полного жизненного цикла заказа"""
        # Создаем пользователя и получаем токен
        init_data = {
            "telegram_id": 987654321,
            "username": "order_test_user",
            "first_name": "Order",
            "last_name": "Test"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
        assert response.status_code == 200
        token = response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Шаг 1: Создаем заказ
        order_data = {
            "service_id": 1,
            "width": 300.0,
            "height": 200.0,
            "quantity": 5,
            "material": "banner",
            "description": "Тестовый заказ",
            "address": "г. Екатеринбург, ул. Тестовая, 1"
        }
        
        response = requests.post(f"{BASE_URL}/orders", headers=headers, json=order_data)
        assert response.status_code == 201
        order = response.json()
        order_id = order["id"]
        assert order["status"] == "pending"
        
        # Шаг 2: Получаем список заказов
        response = requests.get(f"{BASE_URL}/orders", headers=headers)
        assert response.status_code == 200
        orders = response.json()
        assert len(orders) >= 1
        assert any(o["id"] == order_id for o in orders)
        
        # Шаг 3: Получаем конкретный заказ
        response = requests.get(f"{BASE_URL}/orders/{order_id}", headers=headers)
        assert response.status_code == 200
        order = response.json()
        assert order["id"] == order_id
        
        # Шаг 4: Обновляем статус заказа (для админа)
        # Сначала создаем админа
        admin_data = {
            "telegram_id": 111111111,
            "username": "admin_test",
            "first_name": "Admin",
            "last_name": "User",
            "role": "admin"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=admin_data)
        assert response.status_code == 200
        admin_token = response.json()["token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Обновляем статус
        update_data = {"status": "in_progress"}
        response = requests.put(f"{BASE_URL}/orders/{order_id}", headers=admin_headers, json=update_data)
        assert response.status_code == 200
        
        # Проверяем обновленный статус
        response = requests.get(f"{BASE_URL}/orders/{order_id}", headers=headers)
        assert response.status_code == 200
        order = response.json()
        assert order["status"] == "in_progress"
        
        # Шаг 5: Удаляем заказ
        response = requests.delete(f"{BASE_URL}/orders/{order_id}", headers=admin_headers)
        assert response.status_code == 200

class TestIntegrationCalculator:
    """Интеграционные тесты для калькулятора"""
    
    def test_calculator_with_real_services(self):
        """Тест калькулятора с реальными услугами"""
        # Получаем список услуг
        response = requests.get(f"{BASE_URL}/services")
        assert response.status_code == 200
        services = response.json()
        assert len(services) > 0
        
        # Тестируем калькулятор с первой услугой
        service = services[0]
        calc_data = {
            "service_id": service["id"],
            "width": 300.0,
            "height": 200.0,
            "quantity": 5,
            "material": "banner"
        }
        
        response = requests.post(f"{BASE_URL}/calculator/calculate", json=calc_data)
        assert response.status_code == 200
        result = response.json()
        assert "total_price" in result
        assert "price_per_unit" in result
        assert "area" in result
        assert result["total_price"] > 0
    
    def test_calculator_edge_cases(self):
        """Тест калькулятора с граничными значениями"""
        # Тест с минимальными значениями
        calc_data = {
            "service_id": 1,
            "width": 10.0,
            "height": 10.0,
            "quantity": 1,
            "material": "banner"
        }
        
        response = requests.post(f"{BASE_URL}/calculator/calculate", json=calc_data)
        assert response.status_code == 200
        result = response.json()
        assert result["total_price"] > 0
        
        # Тест с большими значениями
        calc_data = {
            "service_id": 1,
            "width": 5000.0,
            "height": 3000.0,
            "quantity": 100,
            "material": "banner"
        }
        
        response = requests.post(f"{BASE_URL}/calculator/calculate", json=calc_data)
        assert response.status_code == 200
        result = response.json()
        assert result["total_price"] > 0

class TestIntegrationServices:
    """Интеграционные тесты для услуг"""
    
    def test_services_availability(self):
        """Тест доступности услуг"""
        response = requests.get(f"{BASE_URL}/services")
        assert response.status_code == 200
        services = response.json()
        assert len(services) > 0
        
        # Проверяем структуру данных услуг
        for service in services:
            assert "id" in service
            assert "name" in service
            assert "description" in service
            assert "base_price" in service
            assert service["base_price"] > 0
    
    def test_service_details(self):
        """Тест получения деталей услуги"""
        # Сначала получаем список услуг
        response = requests.get(f"{BASE_URL}/services")
        assert response.status_code == 200
        services = response.json()
        
        if len(services) > 0:
            service_id = services[0]["id"]
            response = requests.get(f"{BASE_URL}/services/{service_id}")
            assert response.status_code == 200
            service = response.json()
            assert service["id"] == service_id

class TestIntegrationAdmin:
    """Интеграционные тесты для админ-панели"""
    
    def test_admin_dashboard_access(self):
        """Тест доступа к админ-панели"""
        # Создаем админа
        admin_data = {
            "telegram_id": 222222222,
            "username": "admin_dashboard_test",
            "first_name": "Admin",
            "last_name": "Dashboard",
            "role": "admin"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=admin_data)
        assert response.status_code == 200
        admin_token = response.json()["token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Проверяем доступ к статистике
        response = requests.get(f"{BASE_URL}/admin/stats", headers=admin_headers)
        assert response.status_code == 200
        stats = response.json()
        assert "total_orders" in stats
        assert "total_users" in stats
        
        # Проверяем доступ к списку всех заказов
        response = requests.get(f"{BASE_URL}/admin/orders", headers=admin_headers)
        assert response.status_code == 200
        orders = response.json()
        assert isinstance(orders, list)
    
    def test_regular_user_no_admin_access(self):
        """Тест что обычный пользователь не имеет доступа к админке"""
        # Создаем обычного пользователя
        user_data = {
            "telegram_id": 333333333,
            "username": "regular_user",
            "first_name": "Regular",
            "last_name": "User"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=user_data)
        assert response.status_code == 200
        token = response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Проверяем что нет доступа к статистике
        response = requests.get(f"{BASE_URL}/admin/stats", headers=headers)
        assert response.status_code == 403

class TestIntegrationErrorHandling:
    """Интеграционные тесты для обработки ошибок"""
    
    def test_404_handling(self):
        """Тест обработки 404 ошибок"""
        response = requests.get(f"{BASE_URL}/nonexistent")
        assert response.status_code == 404
    
    def test_invalid_json_handling(self):
        """Тест обработки невалидного JSON"""
        response = requests.post(
            f"{BASE_URL}/orders",
            headers={"Content-Type": "application/json"},
            data="invalid json"
        )
        assert response.status_code == 400
    
    def test_missing_required_fields(self):
        """Тест обработки отсутствующих обязательных полей"""
        # Создаем пользователя
        user_data = {
            "telegram_id": 444444444,
            "username": "validation_test",
            "first_name": "Validation",
            "last_name": "Test"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=user_data)
        assert response.status_code == 200
        token = response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Пытаемся создать заказ без обязательных полей
        incomplete_order = {
            "service_id": 1
            # Отсутствуют width, height, quantity и т.д.
        }
        
        response = requests.post(f"{BASE_URL}/orders", headers=headers, json=incomplete_order)
        assert response.status_code == 400

class TestIntegrationPerformance:
    """Интеграционные тесты для производительности"""
    
    def test_multiple_concurrent_requests(self):
        """Тест обработки множественных запросов"""
        import concurrent.futures
        
        def make_request():
            response = requests.get(f"{BASE_URL}/services")
            return response.status_code
        
        # Отправляем 10 параллельных запросов
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_request) for _ in range(10)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # Все запросы должны быть успешными
        assert all(status == 200 for status in results)
    
    def test_response_time(self):
        """Тест времени ответа"""
        import time
        
        start_time = time.time()
        response = requests.get(f"{BASE_URL}/services")
        end_time = time.time()
        
        assert response.status_code == 200
        response_time = end_time - start_time
        assert response_time < 2.0  # Ответ должен быть быстрее 2 секунд

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
