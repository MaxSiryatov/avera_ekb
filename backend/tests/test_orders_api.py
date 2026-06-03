"""
Тесты для API заказов
"""
import pytest
from fastapi.testclient import TestClient


class TestOrdersAPI:
    """Тесты API заказов"""

    def test_create_order(self, client: TestClient, auth_headers):
        """Тест создания заказа"""
        order_data = {
            "product_type": "sign",
            "width": 100,
            "height": 50,
            "material": "pvc",
            "print_type": "solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 1,
            "price": 5000.0,
            "status": "pending",
            "comment": "Тестовый заказ"
        }
        response = client.post("/api/orders", json=order_data, headers=auth_headers)
        assert response.status_code == 201
        result = response.json()
        assert "id" in result
        assert result["product_type"] == "sign"
        assert result["status"] == "pending"
        return result["id"]

    def test_get_orders(self, client: TestClient, auth_headers):
        """Тест получения списка заказов"""
        response = client.get("/api/orders", headers=auth_headers)
        assert response.status_code == 200
        orders = response.json()
        assert isinstance(orders, list)

    def test_get_order_by_id(self, client: TestClient, auth_headers):
        """Тест получения заказа по ID"""
        # Сначала создаем заказ
        order_data = {
            "product_type": "banner",
            "width": 200,
            "height": 100,
            "material": "banner_440",
            "print_type": "eco_solvent",
            "backlight": "none",
            "mounting": True,
            "quantity": 1,
            "price": 8000.0,
            "status": "pending",
            "comment": "Тестовый заказ для получения"
        }
        create_response = client.post("/api/orders", json=order_data, headers=auth_headers)
        order_id = create_response.json()["id"]
        
        # Получаем заказ
        response = client.get(f"/api/orders/{order_id}", headers=auth_headers)
        assert response.status_code == 200
        order = response.json()
        assert order["id"] == order_id
        assert order["product_type"] == "banner"

    def test_update_order_status(self, client: TestClient, auth_headers):
        """Тест обновления статуса заказа"""
        # Сначала создаем заказ
        order_data = {
            "product_type": "sticker",
            "width": 30,
            "height": 30,
            "material": "oracal",
            "print_type": "eco_solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 10,
            "price": 1500.0,
            "status": "pending",
            "comment": "Тестовый заказ для обновления"
        }
        create_response = client.post("/api/orders", json=order_data, headers=auth_headers)
        order_id = create_response.json()["id"]
        
        # Обновляем статус
        update_data = {"status": "in_progress"}
        response = client.patch(f"/api/orders/{order_id}", json=update_data, headers=auth_headers)
        assert response.status_code == 200
        updated_order = response.json()
        assert updated_order["status"] == "in_progress"

    def test_delete_order(self, client: TestClient, auth_headers):
        """Тест удаления заказа"""
        # Сначала создаем заказ
        order_data = {
            "product_type": "lightbox",
            "width": 150,
            "height": 80,
            "material": "acrylic",
            "print_type": "uv",
            "backlight": "led",
            "mounting": False,
            "quantity": 1,
            "price": 12000.0,
            "status": "pending",
            "comment": "Тестовый заказ для удаления"
        }
        create_response = client.post("/api/orders", json=order_data, headers=auth_headers)
        order_id = create_response.json()["id"]
        
        # Удаляем заказ
        response = client.delete(f"/api/orders/{order_id}", headers=auth_headers)
        assert response.status_code == 204
        
        # Проверяем, что заказ удален
        get_response = client.get(f"/api/orders/{order_id}", headers=auth_headers)
        assert get_response.status_code == 404

    def test_create_order_invalid_data(self, client: TestClient, auth_headers):
        """Тест создания заказа с неверными данными"""
        order_data = {
            "product_type": "invalid_type",
            "width": -100,
            "height": 50,
            "material": "pvc",
            "print_type": "solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 0,
            "price": -5000.0,
            "status": "invalid_status",
            "comment": "Тест"
        }
        response = client.post("/api/orders", json=order_data, headers=auth_headers)
        assert response.status_code == 422

    def test_get_orders_unauthorized(self, client: TestClient):
        """Тест получения заказов без авторизации"""
        response = client.get("/api/orders")
        assert response.status_code == 401

    def test_update_order_status_invalid(self, client: TestClient, auth_headers):
        """Тест обновления статуса на неверный"""
        # Сначала создаем заказ
        order_data = {
            "product_type": "sign",
            "width": 100,
            "height": 50,
            "material": "pvc",
            "print_type": "solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 1,
            "price": 5000.0,
            "status": "pending",
            "comment": "Тест"
        }
        create_response = client.post("/api/orders", json=order_data, headers=auth_headers)
        order_id = create_response.json()["id"]
        
        # Пытаемся обновить на неверный статус
        update_data = {"status": "invalid_status"}
        response = client.patch(f"/api/orders/{order_id}", json=update_data, headers=auth_headers)
        assert response.status_code == 422

    def test_get_nonexistent_order(self, client: TestClient, auth_headers):
        """Тест получения несуществующего заказа"""
        response = client.get("/api/orders/999999", headers=auth_headers)
        assert response.status_code == 404

    def test_delete_nonexistent_order(self, client: TestClient, auth_headers):
        """Тест удаления несуществующего заказа"""
        response = client.delete("/api/orders/999999", headers=auth_headers)
        assert response.status_code == 404

    def test_order_status_transitions(self, client: TestClient, auth_headers):
        """Тест переходов статусов заказа"""
        # Создаем заказ
        order_data = {
            "product_type": "sign",
            "width": 100,
            "height": 50,
            "material": "pvc",
            "print_type": "solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 1,
            "price": 5000.0,
            "status": "pending",
            "comment": "Тест переходов статусов"
        }
        create_response = client.post("/api/orders", json=order_data, headers=auth_headers)
        order_id = create_response.json()["id"]
        
        # pending -> in_progress
        response = client.patch(f"/api/orders/{order_id}", json={"status": "in_progress"}, headers=auth_headers)
        assert response.status_code == 200
        
        # in_progress -> completed
        response = client.patch(f"/api/orders/{order_id}", json={"status": "completed"}, headers=auth_headers)
        assert response.status_code == 200
        
        # Проверяем финальный статус
        get_response = client.get(f"/api/orders/{order_id}", headers=auth_headers)
        assert get_response.json()["status"] == "completed"

    def test_get_orders_with_filters(self, client: TestClient, auth_headers):
        """Тест получения заказов с фильтрами"""
        # Создаем заказы с разными статусами
        for status in ["pending", "in_progress", "completed"]:
            order_data = {
                "product_type": "sign",
                "width": 100,
                "height": 50,
                "material": "pvc",
                "print_type": "solvent",
                "backlight": "none",
                "mounting": False,
                "quantity": 1,
                "price": 5000.0,
                "status": status,
                "comment": f"Тестовый заказ {status}"
            }
            client.post("/api/orders", json=order_data, headers=auth_headers)
        
        # Получаем только pending заказы
        response = client.get("/api/orders?status=pending", headers=auth_headers)
        assert response.status_code == 200
        orders = response.json()
        for order in orders:
            assert order["status"] == "pending"
