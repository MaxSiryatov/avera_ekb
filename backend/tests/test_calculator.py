"""
Тесты для калькулятора стоимости
"""
import pytest
from fastapi.testclient import TestClient


class TestCalculator:
    """Тесты калькулятора стоимости"""

    def test_calculate_sign_pvc_solvent(self, client: TestClient):
        """Тест расчета стоимости вывески (ПВЦ + сольвент)"""
        data = {
            "product_type": "sign",
            "width": 100,
            "height": 50,
            "material": "pvc",
            "print_type": "solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 1
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 200
        result = response.json()
        assert "price" in result
        assert "breakdown" in result
        assert result["price"] > 0

    def test_calculate_banner_with_mounting(self, client: TestClient):
        """Тест расчета стоимости баннера с монтажом"""
        data = {
            "product_type": "banner",
            "width": 200,
            "height": 100,
            "material": "banner_440",
            "print_type": "eco_solvent",
            "backlight": "none",
            "mounting": True,
            "quantity": 2
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 200
        result = response.json()
        assert "price" in result
        assert "breakdown" in result
        assert result["price"] > 0

    def test_calculate_lightbox_with_backlight(self, client: TestClient):
        """Тест расчета стоимости лайтбокса с подсветкой"""
        data = {
            "product_type": "lightbox",
            "width": 150,
            "height": 80,
            "material": "acrylic",
            "print_type": "uv",
            "backlight": "led",
            "mounting": False,
            "quantity": 1
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 200
        result = response.json()
        assert "price" in result
        assert "breakdown" in result
        assert result["price"] > 0

    def test_calculate_sticker(self, client: TestClient):
        """Тест расчета стоимости наклейки"""
        data = {
            "product_type": "sticker",
            "width": 30,
            "height": 30,
            "material": "oracal",
            "print_type": "eco_solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 10
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 200
        result = response.json()
        assert "price" in result
        assert "breakdown" in result
        assert result["price"] > 0

    def test_calculate_invalid_product_type(self, client: TestClient):
        """Тест расчета с неверным типом продукта"""
        data = {
            "product_type": "invalid_type",
            "width": 100,
            "height": 50,
            "material": "pvc",
            "print_type": "solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 1
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 400

    def test_calculate_negative_dimensions(self, client: TestClient):
        """Тест расчета с отрицательными размерами"""
        data = {
            "product_type": "sign",
            "width": -100,
            "height": 50,
            "material": "pvc",
            "print_type": "solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 1
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 400

    def test_calculate_zero_quantity(self, client: TestClient):
        """Тест расчета с нулевым количеством"""
        data = {
            "product_type": "sign",
            "width": 100,
            "height": 50,
            "material": "pvc",
            "print_type": "solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 0
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 400

    def test_calculate_large_quantity(self, client: TestClient):
        """Тест расчета с большим количеством"""
        data = {
            "product_type": "sticker",
            "width": 10,
            "height": 10,
            "material": "oracal",
            "print_type": "eco_solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 100
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 200
        result = response.json()
        assert "price" in result
        assert result["price"] > 0

    def test_get_materials(self, client: TestClient):
        """Тест получения списка материалов"""
        response = client.get("/api/calculator/materials")
        assert response.status_code == 200
        materials = response.json()
        assert isinstance(materials, list)
        assert len(materials) > 0

    def test_get_print_types(self, client: TestClient):
        """Тест получения списка типов печати"""
        response = client.get("/api/calculator/print-types")
        assert response.status_code == 200
        print_types = response.json()
        assert isinstance(print_types, list)
        assert len(print_types) > 0

    def test_get_backlight_types(self, client: TestClient):
        """Тест получения списка типов подсветки"""
        response = client.get("/api/calculator/backlight-types")
        assert response.status_code == 200
        backlight_types = response.json()
        assert isinstance(backlight_types, list)
        assert len(backlight_types) > 0

    def test_calculate_breakdown_structure(self, client: TestClient):
        """Тест структуры детализации стоимости"""
        data = {
            "product_type": "sign",
            "width": 100,
            "height": 50,
            "material": "pvc",
            "print_type": "solvent",
            "backlight": "none",
            "mounting": True,
            "quantity": 1
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 200
        result = response.json()
        breakdown = result["breakdown"]
        
        # Проверяем наличие основных компонентов
        assert "material_cost" in breakdown
        assert "print_cost" in breakdown
        assert "mounting_cost" in breakdown
        assert "total" in breakdown
        
        # Проверяем, что все стоимости положительные
        assert breakdown["material_cost"] >= 0
        assert breakdown["print_cost"] >= 0
        assert breakdown["mounting_cost"] >= 0
        assert breakdown["total"] > 0
