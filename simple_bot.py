# simple_bot.py - упрощенная версия с правильной обработкой подключения
import telebot
import os
import sys
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from dotenv import load_dotenv

# Загружаем токен
load_dotenv()

TOKEN = os.getenv('TELEGRAM_TOKEN')

if not TOKEN:
    print("❌ Ошибка: TELEGRAM_TOKEN не найден в .env файле!")
    print("Создайте файл .env с содержимым: TELEGRAM_TOKEN=ваш_токен")
    sys.exit(1)

print(f"🤖 Токен загружен: {TOKEN[:10]}...")

# Настройка сессии requests с правильными параметрами
def create_session():
    """Создание сессии с правильными таймаутами"""
    session = requests.Session()
    
    # Настройка повторных попыток
    retry_strategy = Retry(
        total=3,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET", "OPTIONS", "POST"]
    )
    
    # Создаем адаптер
    adapter = HTTPAdapter(
        max_retries=retry_strategy,
        pool_connections=50,
        pool_maxsize=50
    )
    
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    
    # Устанавливаем таймауты (connect, read)
    session.timeout = (60, 120)
    
    return session

# Создаем бота
print("🔄 Создаем бота...")
bot = telebot.TeleBot(TOKEN)

# Применяем нашу сессию
from telebot import apihelper
apihelper.session = create_session()
apihelper.CONNECT_TIMEOUT = 60
apihelper.READ_TIMEOUT = 120

# Обработчик команды /start
@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(message, "✅ Привет! Бот работает!\n\nОтправь /help для списка команд")

# Обработчик команды /help
@bot.message_handler(commands=['help'])
def help_command(message):
    help_text = """
📚 *Доступные команды:*

/start - Приветствие
/help - Эта справка
/analyze - Анализ рынка (тестовый режим)
/test - Проверка работы бота

⚠️ *Важно:* Бот в тестовом режиме, использует демо-данные
    """
    bot.reply_to(message, help_text, parse_mode='Markdown')

# Обработчик команды /test
@bot.message_handler(commands=['test'])
def test(message):
    bot.reply_to(message, "✅ Бот работает нормально! Подключение стабильно.")

# Обработчик команды /analyze
@bot.message_handler(commands=['analyze'])
def analyze(message):
    # Показываем, что бот печатает
    bot.send_chat_action(message.chat.id, 'typing')
    
    # Отправляем сообщение о начале анализа
    status_msg = bot.send_message(
        message.chat.id,
        "🔍 Анализируем данные... Это может занять несколько секунд."
    )
    
    # Имитация анализа (заглушка)
    time.sleep(2)
    
    analysis = """
📊 *Тестовый анализ рынка*

1️⃣ *Текущая ситуация*
Рынок демонстрирует умеренную волатильность. Технические индикаторы указывают на нейтральную зону.

2️⃣ *Ключевые сигналы*
• RSI: 52.3 (нейтрально)
• SMA 50: выше цены (бычий сигнал)
• Объемы торгов: средние

3️⃣ *Новостной фон*
Согласно тестовым данным, новостной фон нейтральный.

4️⃣ *Сценарии*
🐂 *Бычий:* При удержании выше поддержки
🐻 *Медвежий:* При пробое ключевых уровней
⚖️ *Нейтральный:* Консолидация в текущем диапазоне

5️⃣ *Риски*
• Высокая зависимость от макроэкономических данных
• Возможная волатильность

⚠️ *Важно:* Это тестовый анализ, не инвестиционная рекомендация.
    """
    
    # Обновляем сообщение
    bot.edit_message_text(
        analysis,
        message.chat.id,
        status_msg.message_id,
        parse_mode='Markdown'
    )

# Обработчик всех остальных сообщений
@bot.message_handler(func=lambda message: True)
def echo(message):
    bot.reply_to(
        message,
        "🤔 Я понимаю только команды. Отправь /help для списка команд."
    )

# Функция для проверки подключения с повторными попытками
def test_connection():
    """Проверка подключения к Telegram API"""
    print("\n🔍 Проверяем подключение к Telegram API...")
    
    for attempt in range(3):
        try:
            print(f"Попытка {attempt + 1}/3...")
            bot_info = bot.get_me()
            print(f"✅ Успешно! Бот: @{bot_info.username}")
            print(f"📝 Имя: {bot_info.first_name}")
            print(f"🆔 ID: {bot_info.id}")
            return True
        except Exception as e:
            print(f"⚠️ Ошибка: {e}")
            if attempt < 2:
                print("⏳ Ждем 3 секунды...")
                time.sleep(3)
    
    print("❌ Не удалось подключиться к Telegram API")
    return False

# Главная функция
def main():
    print("\n" + "="*50)
    print("🚀 Запуск Telegram бота")
    print("="*50)
    
    # Проверяем подключение
    if not test_connection():
        print("\n💡 Возможные решения:")
        print("1. Проверьте интернет-соединение")
        print("2. Проверьте правильность токена в .env файле")
        print("3. Убедитесь, что бот не заблокирован")
        print("4. Попробуйте перезапустить бота через BotFather (отправьте /revoke)")
        return
    
    print("\n✅ Бот готов к работе!")
    print("📱 Найдите бота в Telegram и отправьте /start")
    print("⏸️ Нажмите Ctrl+C для остановки\n")
    
    # Запускаем бота с обработкой ошибок
    try:
        # Запускаем с увеличенными таймаутами
        bot.infinity_polling(
            timeout=120,
            long_polling_timeout=120,
            skip_pending=True
        )
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен пользователем")
    except Exception as e:
        print(f"\n❌ Ошибка при работе бота: {e}")
        print("Перезапустите бота командой: python3 simple_bot.py")

if __name__ == '__main__':
    main()
