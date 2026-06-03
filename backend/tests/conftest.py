"""
Фикстуры и общие настройки для pytest
"""
import pytest
import requests
import os
import sys
from typing import Dict, Any

# Добавляем родительскую директорию в путь для импорта модулей
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Базовый URL API
BASE_URL = os.getenv('API_URL', 'http://localhost:5000/api')

# Тестовые данные
TEST_USER = {
    'telegram_id': 123456789,
    'username': 'testuser',
    'first_name': 'Test',
    'last_name': 'User',
    'role': 'user'
}

TEST_ADMIN = {
    'telegram_id': 987654321,
    'username': 'admin',
    'first_name': 'Admin',
    'last_name': 'User',
    'role': 'admin'
}

TEST_ORDER = {
    'material_id': 1,
    'width': 100,
    'height': 50,
    'quantity': 2,
    'address': 'Test Address 123',
    'phone': '+79001234567',
    'comment': 'Test comment'
}

TEST_MATERIAL = {
    'name': 'Test Banner',
    'description': 'Test banner material',
    'price_per_sqm': 500.0,
    'min_width': 10,
    'max_width': 300,
    'min_height': 10,
    'max_height': 200
}


@pytest.fixture(scope="session")
def api_url():
    """Базовый URL API"""
    return BASE_URL


@pytest.fixture(scope="session")
def test_user_data():
    """Данные тестового пользователя"""
    return TEST_USER.copy()


@pytest.fixture(scope="session")
def test_admin_data():
    """Данные тестового администратора"""
    return TEST_ADMIN.copy()


@pytest.fixture(scope="session")
def test_order_data():
    """Данные тестового заказа"""
    return TEST_ORDER.copy()


@pytest.fixture(scope="session")
def test_material_data():
    """Данные тестового материала"""
    return TEST_MATERIAL.copy()


@pytest.fixture(scope="function")
def clean_database(api_url):
    """Очистка базы данных перед каждым тестом"""
    # Удаляем тестовых пользователей
    try:
        requests.delete(f"{api_url}/users/{TEST_USER['telegram_id']}")
        requests.delete(f"{api_url}/users/{TEST_ADMIN['telegram_id']}")
    except:
        pass
    
    yield
    
    # Очистка после теста
    try:
        requests.delete(f"{api_url}/users/{TEST_USER['telegram_id']}")
        requests.delete(f"{api_url}/users/{TEST_ADMIN['telegram_id']}")
    except:
        pass


@pytest.fixture(scope="function")
def auth_token_user(api_url, clean_database):
    """Создает тестового пользователя и возвращает токен авторизации"""
    # Регистрация пользователя
    response = requests.post(f"{api_url}/auth/register", json=TEST_USER)
    assert response.status_code in [200, 201], f"Failed to register user: {response.text}"
    
    # Получение токена
    response = requests.post(f"{api_url}/auth/login", json={
        'telegram_id': TEST_USER['telegram_id']
    })
    assert response.status_code == 200, f"Failed to login: {response.text}"
    
    token = response.json().get('token')
    assert token is not None, "No token received"
    
    return token


@pytest.fixture(scope="function")
def auth_token_admin(api_url, clean_database):
    """Создает тестового администратора и возвращает токен авторизации"""
    # Регистрация администратора
    response = requests.post(f"{api_url}/auth/register", json=TEST_ADMIN)
    assert response.status_code in [200, 201], f"Failed to register admin: {response.text}"
    
    # Получение токена
    response = requests.post(f"{api_url}/auth/login", json={
        'telegram_id': TEST_ADMIN['telegram_id']
    })
    assert response.status_code == 200, f"Failed to login: {response.text}"
    
    token = response.json().get('token')
    assert token is not None, "No token received"
    
    return token


@pytest.fixture(scope="function")
def headers_user(auth_token_user):
    """Заголовки с токеном авторизации пользователя"""
    return {
        'Authorization': f'Bearer {auth_token_user}',
        'Content-Type': 'application/json'
    }


@pytest.fixture(scope="function")
def headers_admin(auth_token_admin):
    """Заголовки с токеном авторизации администратора"""
    return {
        'Authorization': f'Bearer {auth_token_admin}',
        'Content-Type': 'application/json'
    }


@pytest.fixture(scope="function")
def test_order(api_url, headers_user, test_order_data):
    """Создает тестовый заказ и возвращает его данные"""
    response = requests.post(f"{api_url}/orders", json=test_order_data, headers=headers_user)
    assert response.status_code in [200, 201], f"Failed to create order: {response.text}"
    
    order = response.json()
    order_id = order.get('id')
    assert order_id is not None, "No order ID received"
    
    yield order
    
    # Удаление заказа после теста
    try:
        requests.delete(f"{api_url}/orders/{order_id}", headers=headers_user)
    except:
        pass


@pytest.fixture(scope="function")
def test_material(api_url, headers_admin, test_material_data):
    """Создает тестовый материал и возвращает его данные"""
    response = requests.post(f"{api_url}/materials", json=test_material_data, headers=headers_admin)
    assert response.status_code in [200, 201], f"Failed to create material: {response.text}"
    
    material = response.json()
    material_id = material.get('id')
    assert material_id is not None, "No material ID received"
    
    yield material
    
    # Удаление материала после теста
    try:
        requests.delete(f"{api_url}/materials/{material_id}", headers=headers_admin)
    except:
        pass


def pytest_configure(config):
    """Настройка pytest"""
    config.addinivalue_line(
        "markers", "unit: Unit tests"
    )
    config.addinivalue_line(
        "markers", "api: API tests"
    )
    config.addinivalue_line(
        "markers", "integration: Integration tests"
    )
    config.addinivalue_line(
        "markers", "slow: Slow running tests"
    )
