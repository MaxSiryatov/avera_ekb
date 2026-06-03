"""
Нагрузочные тесты для Avera EKB Telegram Mini App
Проверяют производительность и устойчивость системы
"""

import pytest
import requests
import time
import concurrent.futures
from statistics import mean, median, stdev
from datetime import datetime

# Базовый URL API
BASE_URL = "http://localhost:5000/api"

class TestPerformance:
    """Нагрузочные тесты производительности"""
    
    def test_services_load_time(self):
        """Тест времени загрузки услуг"""
        times = []
        for i in range(10):
            start_time = time.time()
            response = requests.get(f"{BASE_URL}/services")
            end_time = time.time()
            times.append(end_time - start_time)
        
        avg_time = mean(times)
        max_time = max(times)
        min_time = min(times)
        
        print(f"\nВремя загрузки услуг (10 запросов):")
        print(f"Среднее: {avg_time:.3f}s")
        print(f"Мин: {min_time:.3f}s")
        print(f"Макс: {max_time:.3f}s")
        
        assert avg_time < 1.0, f"Среднее время ответа слишком велико: {avg_time:.3f}s"
        assert max_time < 2.0, f"Максимальное время ответа слишком велико: {max_time:.3f}s"
    
    def test_concurrent_users(self):
        """Тест работы с множественными пользователями"""
        def simulate_user(user_id):
            """Симуляция действий пользователя"""
            try:
                # Инициализация
                init_data = {
                    "telegram_id": user_id,
                    "username": f"user_{user_id}",
                    "first_name": f"User{user_id}",
                    "last_name": "Test"
                }
                
                start_time = time.time()
                response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
                if response.status_code != 200:
                    return False
                
                token = response.json()["token"]
                headers = {"Authorization": f"Bearer {token}"}
                
                # Получение услуг
                response = requests.get(f"{BASE_URL}/services", headers=headers)
                if response.status_code != 200:
                    return False
                
                # Расчет стоимости
                calc_data = {
                    "service_id": 1,
                    "width": 300.0,
                    "height": 200.0,
                    "quantity": 5,
                    "material": "banner"
                }
                
                response = requests.post(f"{BASE_URL}/calculator/calculate", json=calc_data)
                if response.status_code != 200:
                    return False
                
                end_time = time.time()
                return end_time - start_time
                
            except Exception as e:
                print(f"Ошибка пользователя {user_id}: {e}")
                return False
        
        # Симулируем 20 одновременных пользователей
        num_users = 20
        user_ids = list(range(500000, 500000 + num_users))
        
        start_time = time.time()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_users) as executor:
            futures = [executor.submit(simulate_user, user_id) for user_id in user_ids]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        end_time = time.time()
        total_time = end_time - start_time
        
        successful = [r for r in results if r is not False]
        success_rate = len(successful) / num_users * 100
        
        print(f"\nТест {num_users} одновременных пользователей:")
        print(f"Общее время: {total_time:.2f}s")
        print(f"Успешных запросов: {len(successful)}/{num_users}")
        print(f"Успешность: {success_rate:.1f}%")
        
        if successful:
            avg_user_time = mean(successful)
            print(f"Среднее время на пользователя: {avg_user_time:.3f}s")
        
        assert success_rate >= 95, f"Успешность слишком низкая: {success_rate:.1f}%"
        assert total_time < 30, f"Общее время слишком велико: {total_time:.2f}s"
    
    def test_order_creation_performance(self):
        """Тест производительности создания заказов"""
        # Создаем пользователя
        init_data = {
            "telegram_id": 600000,
            "username": "perf_test_user",
            "first_name": "Performance",
            "last_name": "Test"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
        assert response.status_code == 200
        token = response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Создаем 10 заказов и измеряем время
        times = []
        for i in range(10):
            order_data = {
                "service_id": 1,
                "width": 300.0,
                "height": 200.0,
                "quantity": 5,
                "material": "banner",
                "description": f"Тестовый заказ {i}",
                "address": "г. Екатеринбург, ул. Тестовая, 1"
            }
            
            start_time = time.time()
            response = requests.post(f"{BASE_URL}/orders", headers=headers, json=order_data)
            end_time = time.time()
            
            assert response.status_code == 201
            times.append(end_time - start_time)
        
        avg_time = mean(times)
        max_time = max(times)
        
        print(f"\nПроизводительность создания заказов (10 заказов):")
        print(f"Среднее время: {avg_time:.3f}s")
        print(f"Максимальное время: {max_time:.3f}s")
        
        assert avg_time < 1.0, f"Среднее время создания заказа слишком велико: {avg_time:.3f}s"
        assert max_time < 2.0, f"Максимальное время создания заказа слишком велико: {max_time:.3f}s"
    
    def test_database_query_performance(self):
        """Тест производительности запросов к базе данных"""
        # Создаем пользователя
        init_data = {
            "telegram_id": 700000,
            "username": "db_test_user",
            "first_name": "Database",
            "last_name": "Test"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
        assert response.status_code == 200
        token = response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Создаем 5 заказов
        for i in range(5):
            order_data = {
                "service_id": 1,
                "width": 300.0,
                "height": 200.0,
                "quantity": 5,
                "material": "banner",
                "description": f"Заказ для теста БД {i}",
                "address": "г. Екатеринбург, ул. Тестовая, 1"
            }
            response = requests.post(f"{BASE_URL}/orders", headers=headers, json=order_data)
            assert response.status_code == 201
        
        # Тестируем время получения заказов
        times = []
        for i in range(10):
            start_time = time.time()
            response = requests.get(f"{BASE_URL}/orders", headers=headers)
            end_time = time.time()
            
            assert response.status_code == 200
            times.append(end_time - start_time)
        
        avg_time = mean(times)
        print(f"\nПроизводительность запросов к БД (10 запросов):")
        print(f"Среднее время: {avg_time:.3f}s")
        
        assert avg_time < 0.5, f"Среднее время запроса к БД слишком велико: {avg_time:.3f}s"
    
    def test_memory_leak_check(self):
        """Проверка на утечки памяти"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Выполняем множество операций
        for i in range(100):
            response = requests.get(f"{BASE_URL}/services")
            assert response.status_code == 200
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        print(f"\nПроверка утечек памяти:")
        print(f"Начальная память: {initial_memory:.2f} MB")
        print(f"Конечная память: {final_memory:.2f} MB")
        print(f"Увеличение: {memory_increase:.2f} MB")
        
        # Увеличение памяти не должно быть значительным
        assert memory_increase < 50, f"Возможна утечка памяти: увеличение на {memory_increase:.2f} MB"

class TestStress:
    """Стресс-тесты"""
    
    def test_rapid_requests(self):
        """Тест быстрой последовательности запросов"""
        num_requests = 50
        times = []
        
        for i in range(num_requests):
            start_time = time.time()
            response = requests.get(f"{BASE_URL}/services")
            end_time = time.time()
            
            times.append(end_time - start_time)
            assert response.status_code == 200
        
        avg_time = mean(times)
        p95_time = sorted(times)[int(num_requests * 0.95)]
        
        print(f"\nСтресс-тест ({num_requests} запросов):")
        print(f"Среднее время: {avg_time:.3f}s")
        print(f"95-й перцентиль: {p95_time:.3f}s")
        
        assert avg_time < 1.0, f"Среднее время слишком велико: {avg_time:.3f}s"
        assert p95_time < 2.0, f"95-й перцентиль слишком велик: {p95_time:.3f}s"
    
    def test_large_payload(self):
        """Тест обработки больших данных"""
        # Создаем пользователя
        init_data = {
            "telegram_id": 800000,
            "username": "large_payload_user",
            "first_name": "Large",
            "last_name": "Payload"
        }
        
        response = requests.post(f"{BASE_URL}/auth/init", json=init_data)
        assert response.status_code == 200
        token = response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Создаем заказ с большим описанием
        large_description = "Тестовое описание " * 100  # ~2000 символов
        
        order_data = {
            "service_id": 1,
            "width": 300.0,
            "height": 200.0,
            "quantity": 5,
            "material": "banner",
            "description": large_description,
            "address": "г. Екатеринбург, ул. Тестовая, 1"
        }
        
        start_time = time.time()
        response = requests.post(f"{BASE_URL}/orders", headers=headers, json=order_data)
        end_time = time.time()
        
        assert response.status_code == 201
        processing_time = end_time - start_time
        
        print(f"\nТест больших данных:")
        print(f"Время обработки: {processing_time:.3f}s")
        print(f"Размер описания: {len(large_description)} символов")
        
        assert processing_time < 2.0, f"Время обработки слишком велико: {processing_time:.3f}s"

class TestScalability:
    """Тесты масштабируемости"""
    
    def test_linear_scalability(self):
        """Тест линейной масштабируемости"""
        def make_request():
            start_time = time.time()
            response = requests.get(f"{BASE_URL}/services")
            end_time = time.time()
            return end_time - start_time
        
        # Тестируем с разным количеством параллельных запросов
        user_counts = [1, 5, 10, 15]
        results = {}
        
        for count in user_counts:
            times = []
            with concurrent.futures.ThreadPoolExecutor(max_workers=count) as executor:
                futures = [executor.submit(make_request) for _ in range(count)]
                times = [future.result() for future in concurrent.futures.as_completed(futures)]
            
            avg_time = mean(times)
            results[count] = avg_time
            print(f"{count} пользователей: среднее время = {avg_time:.3f}s")
        
        # Проверяем, что время растет линейно, а не экспоненциально
        # Время для 15 пользователей не должно быть более чем в 20 раз больше времени для 1 пользователя
        ratio = results[15] / results[1]
        print(f"\nКоэффициент масштабируемости (15/1): {ratio:.2f}")
        
        assert ratio < 20, f"Плохая масштабируемость: коэффициент {ratio:.2f}"

def generate_performance_report():
    """Генерация отчета о производительности"""
    print("\n" + "="*60)
    print("ОТЧЕТ О ПРОИЗВОДИТЕЛЬНОСТИ")
    print("="*60)
    print(f"Дата и время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Базовый URL: {BASE_URL}")
    print("="*60)
    
    # Запускаем все тесты производительности
    pytest.main([__file__, "-v", "-s", "--tb=short", "-k", "test_performance or test_stress or test_scalability"])
    
    print("\n" + "="*60)
    print("ЗАВЕРШЕНИЕ ТЕСТИРОВАНИЯ ПРОИЗВОДИТЕЛЬНОСТИ")
    print("="*60)

if __name__ == "__main__":
    generate_performance_report()
