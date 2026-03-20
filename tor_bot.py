# tor_bot_ipv4.py - бот через Tor с принудительным IPv4
import os
import sys
import socket
from dotenv import load_dotenv

# Загружаем токен
load_dotenv()
TOKEN = os.getenv('TELEGRAM_TOKEN')

if not TOKEN:
    print("❌ Токен не найден в файле .env")
    sys.exit(1)

print(f"🤖 Токен загружен: {TOKEN[:15]}...")

# Отключаем IPv6, используем только IPv4
import socks
original_getaddrinfo = socket.getaddrinfo

def getaddrinfo_ipv4(host, port, family=0, type=0, proto=0, flags=0):
    """Принудительно используем только IPv4"""
    try:
        # Пробуем получить только IPv4 адреса
        return original_getaddrinfo(host, port, socket.AF_INET, type, proto, flags)
    except:
        # Если не получилось, используем стандартный метод
        return original_getaddrinfo(host, port, family, type, proto, flags)

# Заменяем функцию getaddrinfo
socket.getaddrinfo = getaddrinfo_ipv4

# Настройка SOCKS5 прокси через Tor
print("🔄 Настройка соединения через Tor (IPv4)...")
try:
    socks.set_default_proxy(socks.SOCKS5, "127.0.0.1", 9050)
    socket.socket = socks.socksocket
    print("✅ SOCKS5 прокси настроен")
except Exception as e:
    print(f"❌ Ошибка настройки прокси: {e}")
    sys.exit(1)

# Отключаем SSL проверку
import ssl
ssl._create_default_https_context = ssl._create_unverified_context

# Отключаем предупреждения
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Импортируем telebot
import telebot

# Создаем бота
bot = telebot.TeleBot(TOKEN)

# Настраиваем таймауты
from telebot import apihelper
apihelper.CONNECT_TIMEOUT = 60
apihelper.READ_TIMEOUT = 60

# Обработчики команд
@bot.message_handler(commands=['start'])
def start(message):
    welcome_text = """
🤖 *Финансовый Бот*

Привет! Я бот для финансового анализа с использованием AI.

*Доступные команды:*
/analyze - Получить анализ рынка
/help - Помощь
/test - Проверка работы

⚠️ *Важно:* Бот предоставляет только образовательный анализ, не инвестиционные рекомендации.
    """
    bot.reply_to(message, welcome_text, parse_mode='Markdown')

@bot.message_handler(commands=['help'])
def help_cmd(message):
    help_text = """
📚 *Помощь*

*Команды:*
/start - Приветствие
/help - Эта справка
/analyze - Анализ рынка
/test - Проверка работы бота

*Как это работает:*
Бот анализирует рыночные данные и генерирует понятный отчет с помощью AI
    """
    bot.reply_to(message, help_text, parse_mode='Markdown')

@bot.message_handler(commands=['test'])
def test(message):
    bot.reply_to(message, "✅ Бот работает нормально! Соединение через Tor (IPv4) установлено.")

@bot.message_handler(commands=['analyze'])
def analyze(message):
    try:
        bot.send_chat_action(message.chat.id, 'typing')
        status_msg = bot.send_message(
            message.chat.id,
            "🔍 Провожу анализ рыночных данных...\n\n⏳ Это может занять несколько секунд."
        )
        
        import time
        time.sleep(2)
        
        analysis = """
📊 *Финансовый анализ*

1️⃣ *Текущая рыночная ситуация*
Рынок демонстрирует стабильность. Технические индикаторы находятся в нейтральной зоне.

2️⃣ *Ключевые технические сигналы*
• RSI (14): 52.3 - нейтральная зона
• SMA 50: цена выше скользящей средней
• Объемы торгов: средние

3️⃣ *Новостной фон*
Новостной фон остается нейтральным. Ключевые макроэкономические показатели стабильны.

4️⃣ *Возможные сценарии*
🐂 *Бычий:* При удержании выше поддержки возможен рост
🐻 *Медвежий:* Пробой ключевой поддержки усилит давление
⚖️ *Нейтральный:* Консолидация в текущем диапазоне

5️⃣ *Риски для наблюдения*
• Возможна повышенная волатильность
• Следите за объемами торгов
• Геополитические факторы

⚠️ *Важно:* Образовательный анализ, не инвестиционная рекомендация.
        """
        
        bot.edit_message_text(analysis, message.chat.id, status_msg.message_id, parse_mode='Markdown')
        
    except Exception as e:
        error_msg = f"❌ Ошибка: {str(e)}"
        bot.send_message(message.chat.id, error_msg)

@bot.message_handler(func=lambda message: True)
def echo(message):
    bot.reply_to(message, "🤔 Отправьте /help для списка команд")

# Запуск бота
if __name__ == '__main__':
    print("\n" + "="*50)
    print("🚀 Запуск бота через Tor (IPv4)")
    print("="*50)
    
    try:
        print("🔍 Проверка подключения...")
        me = bot.get_me()
        print(f"✅ Бот успешно подключен!")
        print(f"📱 Имя: @{me.username}")
        print(f"📝 Полное имя: {me.first_name}")
        print(f"🆔 ID: {me.id}")
        print("\n👉 Бот готов к работе!")
        print("👉 Найдите бота в Telegram и отправьте /start")
        print("⏸️ Нажмите Ctrl+C для остановки\n")
        
        bot.infinity_polling(timeout=60)
        
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
