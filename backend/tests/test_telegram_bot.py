"""
Тесты для Telegram бота
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from app import app, db
from models import User, Material, Price, Order
from telegram_bot import handle_message, handle_callback_query, send_order_notification


class TestTelegramBot(unittest.TestCase):
    """Тесты Telegram бота"""
    
    def setUp(self):
        """Настройка перед каждым тестом"""
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        
        with app.app_context():
            db.create_all()
            
            # Создаем тестового пользователя
            self.user = User(
                telegram_id=123456789,
                username='testuser',
                role='client'
            )
            db.session.add(self.user)
            
            # Создаем админа
            self.admin = User(
                telegram_id=987654321,
                username='admin',
                role='admin'
            )
            db.session.add(self.admin)
            
            # Создаем тестовый материал
            self.material = Material(
                name='Баннер 440гр',
                description='Плотный баннер',
                unit='м²'
            )
            db.session.add(self.material)
            
            # Создаем тестовую цену
            self.price = Price(
                material_id=self.material.id,
                price=450.00,
                min_quantity=1,
                valid_from=datetime.utcnow()
            )
            db.session.add(self.price)
            
            db.session.commit()
    
    def tearDown(self):
        """Очистка после каждого теста"""
        with app.app_context():
            db.session.remove()
            db.drop_all()
    
    @patch('telegram_bot.bot')
    def test_handle_start_command(self, mock_bot):
        """Тест обработки команды /start"""
        message = Mock()
        message.chat.id = 123456789
        message.from_user.id = 123456789
        message.from_user.username = 'testuser'
        message.text = '/start'
        
        handle_message(message)
        
        # Проверяем, что было отправлено приветственное сообщение
        self.assertTrue(mock_bot.send_message.called)
        call_args = mock_bot.send_message.call_args
        self.assertIn('Добро пожаловать', call_args[1]['text'])
    
    @patch('telegram_bot.bot')
    def test_handle_help_command(self, mock_bot):
        """Тест обработки команды /help"""
        message = Mock()
        message.chat.id = 123456789
        message.text = '/help'
        
        handle_message(message)
        
        # Проверяем, что была отправлена справка
        self.assertTrue(mock_bot.send_message.called)
        call_args = mock_bot.send_message.call_args
        self.assertIn('помощь', call_args[1]['text'].lower())
    
    @patch('telegram_bot.bot')
    def test_handle_unknown_command(self, mock_bot):
        """Тест обработки неизвестной команды"""
        message = Mock()
        message.chat.id = 123456789
        message.text = '/unknown_command'
        
        handle_message(message)
        
        # Проверяем, что было отправлено сообщение об ошибке
        self.assertTrue(mock_bot.send_message.called)
        call_args = mock_bot.send_message.call_args
        self.assertIn('неизвестная', call_args[1]['text'].lower())
    
    @patch('telegram_bot.bot')
    def test_handle_callback_query(self, mock_bot):
        """Тест обработки callback query"""
        callback_query = Mock()
        callback_query.id = 'test_callback_id'
        callback_query.message.chat.id = 123456789
        callback_query.data = 'material_1'
        
        with app.app_context():
            material_id = self.material.id
            callback_query.data = f'material_{material_id}'
        
        handle_callback_query(callback_query)
        
        # Проверяем, что callback был обработан
        self.assertTrue(mock_bot.answer_callback_query.called)
    
    @patch('telegram_bot.bot')
    def test_send_order_notification(self, mock_bot):
        """Тест отправки уведомления о заказе"""
        with app.app_context():
            # Создаем тестовый заказ
            order = Order(
                user_id=self.user.id,
                material_id=self.material.id,
                width=3.0,
                height=2.0,
                quantity=1,
                total_price=2700.00,
                status='pending'
            )
            db.session.add(order)
            db.session.commit()
            
            send_order_notification(order)
            
            # Проверяем, что уведомление было отправлено админу
            self.assertTrue(mock_bot.send_message.called)
            call_args = mock_bot.send_message.call_args
            self.assertEqual(call_args[1]['chat_id'], self.admin.telegram_id)
            self.assertIn('новый заказ', call_args[1]['text'].lower())
    
    @patch('telegram_bot.bot')
    def test_handle_user_registration(self, mock_bot):
        """Тест регистрации нового пользователя"""
        message = Mock()
        message.chat.id = 999999999
        message.from_user.id = 999999999
        message.from_user.username = 'newuser'
        message.text = '/start'
        
        handle_message(message)
        
        # Проверяем, что пользователь был создан
        with app.app_context():
            user = User.query.filter_by(telegram_id=999999999).first()
            self.assertIsNotNone(user)
            self.assertEqual(user.username, 'newuser')
            self.assertEqual(user.role, 'client')
    
    @patch('telegram_bot.bot')
    def test_handle_materials_list(self, mock_bot):
        """Тест получения списка материалов"""
        message = Mock()
        message.chat.id = 123456789
        message.text = '/materials'
        
        handle_message(message)
        
        # Проверяем, что был отправлен список материалов
        self.assertTrue(mock_bot.send_message.called)
        call_args = mock_bot.send_message.call_args
        self.assertIn('материалы', call_args[1]['text'].lower())
    
    @patch('telegram_bot.bot')
    def test_handle_orders_list(self, mock_bot):
        """Тест получения списка заказов"""
        with app.app_context():
            # Создаем тестовый заказ
            order = Order(
                user_id=self.user.id,
                material_id=self.material.id,
                width=3.0,
                height=2.0,
                quantity=1,
                total_price=2700.00,
                status='pending'
            )
            db.session.add(order)
            db.session.commit()
        
        message = Mock()
        message.chat.id = 123456789
        message.text = '/orders'
        
        handle_message(message)
        
        # Проверяем, что был отправлен список заказов
        self.assertTrue(mock_bot.send_message.called)
        call_args = mock_bot.send_message.call_args
        self.assertIn('заказы', call_args[1]['text'].lower())
    
    @patch('telegram_bot.bot')
    def test_handle_admin_commands(self, mock_bot):
        """Тест обработки админских команд"""
        message = Mock()
        message.chat.id = 987654321
        message.text = '/admin_stats'
        
        handle_message(message)
        
        # Проверяем, что была отправлена статистика
        self.assertTrue(mock_bot.send_message.called)
        call_args = mock_bot.send_message.call_args
        self.assertIn('статистика', call_args[1]['text'].lower())
    
    @patch('telegram_bot.bot')
    def test_handle_non_admin_admin_commands(self, mock_bot):
        """Тест обработки админских команд обычным пользователем"""
        message = Mock()
        message.chat.id = 123456789
        message.text = '/admin_stats'
        
        handle_message(message)
        
        # Проверяем, что было отправлено сообщение об ошибке доступа
        self.assertTrue(mock_bot.send_message.called)
        call_args = mock_bot.send_message.call_args
        self.assertIn('доступ', call_args[1]['text'].lower())


if __name__ == '__main__':
    unittest.main()
