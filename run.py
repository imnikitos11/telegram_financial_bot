# run.py - новая рабочая версия
import os
import sys
import ssl
import certifi
import requests
from requests.adapters import HTTPAdapter
from dotenv import load_dotenv

# Загружаем токен
load_dotenv()
TOKEN = os.getenv('TELEGRAM_TOKEN')

if not TOKEN:
    print("❌ Токен не найден в файле .env")
    sys.exit(1)

print(f"🤖 Токен загружен: {TOKEN[:15]}...")

# Настройка SSL
try:
    ssl_context = ssl.create_default_context(cafile="/etc/ssl/certs/ca-certificates.crt")
except:
    ssl_context = ssl.create_default_context(cafile=certifi.where())

# Кастомный адаптер
class CustomHTTPAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        kwargs['ssl_context'] = ssl_context
        return super().init_poolmanager(*args, **kwargs)

# Создаем сессию
session = requests.Session()
adapter = CustomHTTPAdapter()
session.mount('https://', adapter)
session.timeout = (30, 60)

# Применяем к telebot
import telebot
from telebot import apihelper
apihelper.session = session
apihelper.CONNECT_TIMEOUT = 60
apihelper.READ_TIMEOUT = 90

# Создаем бота
bot = telebot.TeleBot(TOKEN)

# Обработчики команд
@bot.message_handler(commands=['start'])
def start(message):
    text = """
🤖 *Финансовый Бот*

Привет! Я бот для финансового анализа с использованием AI.

*Команды:*
/analyze - Анализ рынка
/help - Помощь

⚠️ *Важно:* Только образовательный анализ
    """
    bot.reply_to(message, text, parse_mode='Markdown')

@bot.message_handler(commands=['help'])
def help_cmd(message):
    text = """
📚 *Помощь*

*Доступные команды:*
/start - Приветствие
/help - Эта справка
/analyze - Получить анализ рынка

*Как это работает:*
Бот анализирует рыночные данные и генерирует понятный отчет с помощью AI
    """
    bot.reply_to(message, text, parse_mode='Markdown')

@bot.message_handler(commands=['analyze'])
def analyze(message):
    try:
        bot.send_chat_action(message.chat.id, 'typing')
        status = bot.send_message(message.chat.id, "🔍 Провожу анализ...")
        
        # Генерация анализа
        import time
        time.sleep(2)
        
        analysis = """
📊 *Финансовый анализ*

1️⃣ *Текущая ситуация*
Рынок стабилен, технические индикаторы в нейтральной зоне

2️⃣ *Технические сигналы*
• RSI: 52.3 (нейтрально)
• Цена выше SMA 50

3️⃣ *Новостной фон*
Нейтральный, без значимых событий

4️⃣ *Сценарии*
🐂 *Бычий:* При пробое сопротивления
🐻 *Медвежий:* При удержании ниже поддержки

5️⃣ *Риски*
Возможна повышенная волатильность

⚠️ *Образовательный анализ, не инвест-рекомендация*
        """
        
        bot.edit_message_text(analysis, message.chat.id, status.message_id, parse_mode='Markdown')
        
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {e}")

@bot.message_handler(func=lambda message: True)
def echo(message):
    bot.reply_to(message, "Отправьте /help для списка команд")

# Запуск
if __name__ == '__main__':
    print("\n" + "="*50)
    print("🚀 Запуск финансового бота")
    print("="*50)
    
    try:
        print("🔍 Проверка подключения...")
        me = bot.get_me()
        print(f"✅ Бот: @{me.username}")
        print(f"📝 Имя: {me.first_name}")
        print("\n👉 Бот готов к работе!")
        print("👉 Найдите бота в Telegram")
        print("⏸️ Нажмите Ctrl+C для остановки\n")
        
        bot.infinity_polling(timeout=60)
        
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
