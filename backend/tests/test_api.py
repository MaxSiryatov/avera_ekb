"""
Тесты для API endpoints
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


class TestAPI:
    """Тесты API endpoints"""

    def test_health_check(self, client: TestClient):
        """Тест проверки работоспособности API"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_get_current_user_unauthorized(self, client: TestClient):
        """Тест получения текущего пользователя без авторизации"""
        response = client.get("/api/users/me")
        assert response.status_code == 401

    def test_get_current_user_authorized(self, client: TestClient, auth_headers: dict):
        """Тест получения текущего пользователя с авторизацией"""
        response = client.get("/api/users/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "telegram_id" in data
        assert "username" in data

    def test_get_orders_empty(self, client: TestClient, auth_headers: dict):
        """Тест получения пустого списка заказов"""
        response = client.get("/api/orders", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_create_order(self, client: TestClient, auth_headers: dict):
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
            "status": "pending"
        }
        response = client.post("/api/orders", json=order_data, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["product_type"] == order_data["product_type"]
        assert data["price"] == order_data["price"]

    def test_create_order_invalid_data(self, client: TestClient, auth_headers: dict):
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
            "price": 5000.0,
            "status": "pending"
        }
        response = client.post("/api/orders", json=order_data, headers=auth_headers)
        assert response.status_code == 422

    def test_get_order_by_id(self, client: TestClient, auth_headers: dict):
        """Тест получения заказа по ID"""
        # Сначала создаем заказ
        order_data = {
            "product_type": "banner",
            "width": 200,
            "height": 100,
            "material": "banner_440",
            "print_type": "solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 1,
            "price": 8000.0,
            "status": "pending"
        }
        create_response = client.post("/api/orders", json=order_data, headers=auth_headers)
        order_id = create_response.json()["id"]

        # Получаем заказ по ID
        response = client.get(f"/api/orders/{order_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == order_id
        assert data["product_type"] == order_data["product_type"]

    def test_get_order_not_found(self, client: TestClient, auth_headers: dict):
        """Тест получения несуществующего заказа"""
        response = client.get("/api/orders/999999", headers=auth_headers)
        assert response.status_code == 404

    def test_update_order_status(self, client: TestClient, auth_headers: dict):
        """Тест обновления статуса заказа"""
        # Сначала создаем заказ
        order_data = {
            "product_type": "sticker",
            "width": 50,
            "height": 30,
            "material": "oracal",
            "print_type": "eco_solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 10,
            "price": 3000.0,
            "status": "pending"
        }
        create_response = client.post("/api/orders", json=order_data, headers=auth_headers)
        order_id = create_response.json()["id"]

        # Обновляем статус
        update_data = {"status": "in_progress"}
        response = client.patch(f"/api/orders/{order_id}/status", json=update_data, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"

    def test_update_order_status_invalid(self, client: TestClient, auth_headers: dict):
        """Тест обновления статуса заказа с неверным статусом"""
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
            "status": "pending"
        }
        create_response = client.post("/api/orders", json=order_data, headers=auth_headers)
        order_id = create_response.json()["id"]

        # Пытаемся обновить на неверный статус
        update_data = {"status": "invalid_status"}
        response = client.patch(f"/api/orders/{order_id}/status", json=update_data, headers=auth_headers)
        assert response.status_code == 422

    def test_delete_order(self, client: TestClient, auth_headers: dict):
        """Тест удаления заказа"""
        # Сначала создаем заказ
        order_data = {
            "product_type": "lightbox",
            "width": 120,
            "height": 60,
            "material": "acrylic",
            "print_type": "uv",
            "backlight": "led",
            "mounting": True,
            "quantity": 1,
            "price": 15000.0,
            "status": "pending"
        }
        create_response = client.post("/api/orders", json=order_data, headers=auth_headers)
        order_id = create_response.json()["id"]

        # Удаляем заказ
        response = client.delete(f"/api/orders/{order_id}", headers=auth_headers)
        assert response.status_code == 200

        # Проверяем, что заказ удален
        get_response = client.get(f"/api/orders/{order_id}", headers=auth_headers)
        assert get_response.status_code == 404

    def test_get_materials_list(self, client: TestClient):
        """Тест получения списка материалов"""
        response = client.get("/api/materials")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_get_print_types_list(self, client: TestClient):
        """Тест получения списка типов печати"""
        response = client.get("/api/print-types")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_get_backlight_types_list(self, client: TestClient):
        """Тест получения списка типов подсветки"""
        response = client.get("/api/backlight-types")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_webhook_setup(self, client: TestClient):
        """Тест настройки webhook"""
        webhook_data = {
            "url": "https://your-domain.com/webhook"
        }
        response = client.post("/api/telegram/webhook", json=webhook_data)
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert data["status"] == "success"

    def test_webhook_info(self, client: TestClient):
        """Тест получения информации о webhook"""
        response = client.get("/api/telegram/webhook")
        assert response.status_code == 200
        data = response.json()
        assert "url" in data or data.get("url") is None

    def test_cors_headers(self, client: TestClient):
        """Тест CORS заголовков"""
        response = client.options("/api/calculator/materials", headers={
            "Origin": "https://your-domain.com",
            "Access-Control-Request-Method": "GET"
        })
        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers
