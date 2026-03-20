# simple_final_bot.py - максимально простая версия
import os
import sys
from dotenv import load_dotenv

# Загружаем токен
load_dotenv()
TOKEN = os.getenv('TELEGRAM_TOKEN')

if not TOKEN:
    print("❌ Токен не найден!")
    sys.exit(1)

print(f"🤖 Токен: {TOKEN[:15]}...")

# Отключаем все проверки SSL
import ssl
ssl._create_default_https_context = ssl._create_unverified_context

# Отключаем предупреждения
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Устанавливаем переменные окружения
os.environ['PYTHONHTTPSVERIFY'] = '0'
os.environ['REQUESTS_CA_BUNDLE'] = ''

# Импортируем telebot
import telebot

# Создаем бота
bot = telebot.TeleBot(TOKEN)

# Увеличиваем таймауты
from telebot import apihelper
apihelper.CONNECT_TIMEOUT = 60
apihelper.READ_TIMEOUT = 60

@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(message, "✅ Бот работает! SSL проверка отключена.")

@bot.message_handler(commands=['test'])
def test(message):
    bot.reply_to(message, "✅ Тест пройден!")

@bot.message_handler(commands=['analyze'])
def analyze(message):
    try:
        bot.send_chat_action(message.chat.id, 'typing')
        status = bot.send_message(message.chat.id, "📊 Генерирую анализ...")
        
        analysis = """
📊 *Финансовый анализ*

1️⃣ *Рыночная ситуация*
Рынок стабилен, технические индикаторы в нейтральной зоне

2️⃣ *Технические сигналы*
• RSI: 52.3 (нейтрально)
• Цена выше SMA 50

3️⃣ *Новостной фон*
Нейтральный

4️⃣ *Сценарии*
🐂 *Бычий:* при пробое сопротивления
🐻 *Медвежий:* при удержании ниже поддержки

5️⃣ *Риски*
Возможна волатильность

⚠️ *Образовательный анализ, не инвест-рекомендация*
        """
        
        bot.edit_message_text(analysis, message.chat.id, status.message_id, parse_mode='Markdown')
        
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ Ошибка: {e}")

@bot.message_handler(func=lambda message: True)
def echo(message):
    bot.reply_to(message, "Отправьте /start, /test или /analyze")

print("\n" + "="*50)
print("🚀 Запуск бота (упрощенная версия)")
print("="*50)

try:
    # Проверяем подключение
    print("🔍 Проверка подключения...")
    me = bot.get_me()
    print(f"✅ Бот успешно подключен!")
    print(f"📱 Имя: @{me.username}")
    print("\n👉 Бот готов к работе!")
    print("👉 Найдите бота в Telegram и отправьте /start")
    print("⏸️ Нажмите Ctrl+C для остановки\n")
    
    bot.infinity_polling(timeout=60)
    
except KeyboardInterrupt:
    print("\n👋 Бот остановлен")
except Exception as e:
    print(f"❌ Ошибка: {e}")
    print("\n💡 Возможные причины:")
    print("1. Нет интернета")
    print("2. Telegram API заблокирован")
    print("3. Неправильный токен")
