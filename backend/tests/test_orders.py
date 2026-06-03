"""
Тесты для API заказов
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


class TestOrders:
    """Тесты API заказов"""

    def test_create_order(self, client: TestClient, test_user_data):
        """Тест создания заказа"""
        # Сначала создаем пользователя
        user_response = client.post("/api/auth/register", json=test_user_data)
        assert user_response.status_code == 200
        user_data = user_response.json()
        user_id = user_data["id"]

        # Создаем заказ
        order_data = {
            "user_id": user_id,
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
        response = client.post("/api/orders/", json=order_data)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["user_id"] == user_id
        assert data["status"] == "pending"
        assert data["price"] == 5000.0

    def test_get_user_orders(self, client: TestClient, test_user_data):
        """Тест получения заказов пользователя"""
        # Создаем пользователя
        user_response = client.post("/api/auth/register", json=test_user_data)
        assert user_response.status_code == 200
        user_data = user_response.json()
        user_id = user_data["id"]

        # Создаем несколько заказов
        for i in range(3):
            order_data = {
                "user_id": user_id,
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
            client.post("/api/orders/", json=order_data)

        # Получаем заказы пользователя
        response = client.get(f"/api/orders/user/{user_id}")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 3

    def test_get_order_by_id(self, client: TestClient, test_user_data):
        """Тест получения заказа по ID"""
        # Создаем пользователя
        user_response = client.post("/api/auth/register", json=test_user_data)
        assert user_response.status_code == 200
        user_data = user_response.json()
        user_id = user_data["id"]

        # Создаем заказ
        order_data = {
            "user_id": user_id,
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
        create_response = client.post("/api/orders/", json=order_data)
        assert create_response.status_code == 200
        order_id = create_response.json()["id"]

        # Получаем заказ по ID
        response = client.get(f"/api/orders/{order_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == order_id
        assert data["user_id"] == user_id

    def test_update_order_status(self, client: TestClient, test_user_data):
        """Тест обновления статуса заказа"""
        # Создаем пользователя
        user_response = client.post("/api/auth/register", json=test_user_data)
        assert user_response.status_code == 200
        user_data = user_response.json()
        user_id = user_data["id"]

        # Создаем заказ
        order_data = {
            "user_id": user_id,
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
        create_response = client.post("/api/orders/", json=order_data)
        assert create_response.status_code == 200
        order_id = create_response.json()["id"]

        # Обновляем статус
        update_data = {"status": "in_progress"}
        response = client.put(f"/api/orders/{order_id}/status", json=update_data)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"

    def test_delete_order(self, client: TestClient, test_user_data):
        """Тест удаления заказа"""
        # Создаем пользователя
        user_response = client.post("/api/auth/register", json=test_user_data)
        assert user_response.status_code == 200
        user_data = user_response.json()
        user_id = user_data["id"]

        # Создаем заказ
        order_data = {
            "user_id": user_id,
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
        create_response = client.post("/api/orders/", json=order_data)
        assert create_response.status_code == 200
        order_id = create_response.json()["id"]

        # Удаляем заказ
        response = client.delete(f"/api/orders/{order_id}")
        assert response.status_code == 200

        # Проверяем, что заказ удален
        get_response = client.get(f"/api/orders/{order_id}")
        assert get_response.status_code == 404

    def test_get_all_orders_admin(self, client: TestClient, test_user_data, admin_user_data):
        """Тест получения всех заказов (админ)"""
        # Создаем обычного пользователя
        user_response = client.post("/api/auth/register", json=test_user_data)
        assert user_response.status_code == 200
        user_data = user_response.json()
        user_id = user_data["id"]

        # Создаем админа
        admin_response = client.post("/api/auth/register", json=admin_user_data)
        assert admin_response.status_code == 200
        admin_data = admin_response.json()
        admin_id = admin_data["id"]

        # Создаем заказы для обычного пользователя
        for i in range(2):
            order_data = {
                "user_id": user_id,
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
            client.post("/api/orders/", json=order_data)

        # Создаем заказ для админа
        admin_order_data = {
            "user_id": admin_id,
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
        client.post("/api/orders/", json=admin_order_data)

        # Получаем все заказы
        response = client.get("/api/orders/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 3

    def test_create_order_invalid_data(self, client: TestClient):
        """Тест создания заказа с неверными данными"""
        order_data = {
            "user_id": 999,  # Несуществующий пользователь
            "product_type": "invalid_type",
            "width": -100,
            "height": 50,
            "material": "pvc",
            "print_type": "solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 0,
            "price": -5000.0,
            "status": "invalid_status"
        }
        response = client.post("/api/orders/", json=order_data)
        assert response.status_code == 400

    def test_get_nonexistent_order(self, client: TestClient):
        """Тест получения несуществующего заказа"""
        response = client.get("/api/orders/999999")
        assert response.status_code == 404

    def test_update_nonexistent_order_status(self, client: TestClient):
        """Тест обновления статуса несуществующего заказа"""
        update_data = {"status": "in_progress"}
        response = client.put("/api/orders/999999/status", json=update_data)
        assert response.status_code == 404

    def test_delete_nonexistent_order(self, client: TestClient):
        """Тест удаления несуществующего заказа"""
        response = client.delete("/api/orders/999999")
        assert response.status_code == 404
