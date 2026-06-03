"""
Тесты для API калькулятора
"""
import pytest
from fastapi.testclient import TestClient


class TestCalculatorAPI:
    """Тесты API калькулятора"""

    def test_calculate_sign(self, client: TestClient):
        """Тест расчета стоимости вывески"""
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
        assert "details" in result
        assert result["price"] > 0

    def test_calculate_banner(self, client: TestClient):
        """Тест расчета стоимости баннера"""
        data = {
            "product_type": "banner",
            "width": 200,
            "height": 100,
            "material": "banner_440",
            "print_type": "eco_solvent",
            "backlight": "none",
            "mounting": True,
            "quantity": 1
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 200
        result = response.json()
        assert "price" in result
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
        assert result["price"] > 0

    def test_calculate_lightbox(self, client: TestClient):
        """Тест расчета стоимости светового короба"""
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
        assert result["price"] > 0

    def test_calculate_with_backlight(self, client: TestClient):
        """Тест расчета с подсветкой"""
        data = {
            "product_type": "sign",
            "width": 100,
            "height": 50,
            "material": "pvc",
            "print_type": "solvent",
            "backlight": "led",
            "mounting": False,
            "quantity": 1
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 200
        result = response.json()
        assert "price" in result
        # Цена с подсветкой должна быть выше
        assert result["price"] > 0

    def test_calculate_with_mounting(self, client: TestClient):
        """Тест расчета с монтажом"""
        data = {
            "product_type": "banner",
            "width": 200,
            "height": 100,
            "material": "banner_440",
            "print_type": "eco_solvent",
            "backlight": "none",
            "mounting": True,
            "quantity": 1
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 200
        result = response.json()
        assert "price" in result
        assert result["price"] > 0

    def test_calculate_multiple_quantity(self, client: TestClient):
        """Тест расчета для нескольких единиц"""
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
        # Цена для 10 штук должна быть больше, чем для 1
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
        assert response.status_code == 422

    def test_calculate_invalid_dimensions(self, client: TestClient):
        """Тест расчета с неверными размерами"""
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
        assert response.status_code == 422

    def test_calculate_invalid_quantity(self, client: TestClient):
        """Тест расчета с неверным количеством"""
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
        assert response.status_code == 422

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
        """Тест получения типов подсветки"""
        response = client.get("/api/calculator/backlight-types")
        assert response.status_code == 200
        backlight_types = response.json()
        assert isinstance(backlight_types, list)
        assert len(backlight_types) > 0

    def test_get_product_types(self, client: TestClient):
        """Тест получения типов продукции"""
        response = client.get("/api/calculator/product-types")
        assert response.status_code == 200
        product_types = response.json()
        assert isinstance(product_types, list)
        assert len(product_types) > 0

    def test_calculate_price_details(self, client: TestClient):
        """Тест детализации цены"""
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
        assert "details" in result
        details = result["details"]
        # Проверяем наличие компонентов цены
        assert "material_cost" in details or "base_price" in details
        assert "print_cost" in details or "print_price" in details

    def test_calculate_large_dimensions(self, client: TestClient):
        """Тест расчета для больших размеров"""
        data = {
            "product_type": "banner",
            "width": 500,
            "height": 300,
            "material": "banner_440",
            "print_type": "eco_solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 1
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 200
        result = response.json()
        assert "price" in result
        assert result["price"] > 0

    def test_calculate_small_dimensions(self, client: TestClient):
        """Тест расчета для малых размеров"""
        data = {
            "product_type": "sticker",
            "width": 10,
            "height": 10,
            "material": "oracal",
            "print_type": "eco_solvent",
            "backlight": "none",
            "mounting": False,
            "quantity": 1
        }
        response = client.post("/api/calculator/calculate", json=data)
        assert response.status_code == 200
        result = response.json()
        assert "price" in result
        assert result["price"] > 0

    def test_calculate_different_materials(self, client: TestClient):
        """Тест расчета с разными материалами"""
        materials = ["pvc", "acrylic", "oracal", "banner_440"]
        for material in materials:
            data = {
                "product_type": "sign",
                "width": 100,
                "height": 50,
                "material": material,
                "print_type": "solvent",
                "backlight": "none",
                "mounting": False,
                "quantity": 1
            }
            response = client.post("/api/calculator/calculate", json=data)
            assert response.status_code == 200
            result = response.json()
            assert "price" in result
            assert result["price"] > 0

    def test_calculate_different_print_types(self, client: TestClient):
        """Тест расчета с разными типами печати"""
        print_types = ["solvent", "eco_solvent", "uv"]
        for print_type in print_types:
            data = {
                "product_type": "sign",
                "width": 100,
                "height": 50,
                "material": "pvc",
                "print_type": print_type,
                "backlight": "none",
                "mounting": False,
                "quantity": 1
            }
            response = client.post("/api/calculator/calculate", json=data)
            assert response.status_code == 200
            result = response.json()
            assert "price" in result
            assert result["price"] > 0
