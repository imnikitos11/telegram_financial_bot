# run.py - новая рабочая версия
import os
import sys
import ssl
import certifi
import requests
import logging
import time
from datetime import datetime
from requests.adapters import HTTPAdapter
from dotenv import load_dotenv

import telebot
from telebot import apihelper
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

from data_loader import DataLoader
from sentiment_analyzer import SentimentAnalyzer
from llm_manager import LLMManager
from chart_builder import ChartBuilder


# =========================
# Загрузка переменных
# =========================
load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")

if not TOKEN:
    print("❌ Токен не найден в файле .env")
    sys.exit(1)


# =========================
# Логирование
# =========================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# =========================
# SSL / requests session
# =========================
try:
    ssl_context = ssl.create_default_context(cafile="/etc/ssl/certs/ca-certificates.crt")
except Exception:
    ssl_context = ssl.create_default_context(cafile=certifi.where())


class CustomHTTPAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        kwargs["ssl_context"] = ssl_context
        return super().init_poolmanager(*args, **kwargs)


session = requests.Session()
adapter = CustomHTTPAdapter()
session.mount("https://", adapter)

apihelper.session = session
apihelper.CONNECT_TIMEOUT = 60
apihelper.READ_TIMEOUT = 90


# =========================
# Инициализация бота и модулей
# =========================
bot = telebot.TeleBot(TOKEN)
data_loader = DataLoader()
sentiment_analyzer = SentimentAnalyzer()
llm_manager = LLMManager(model="qwen2.5:7b", base_url="http://127.0.0.1:11434")
chart_builder = ChartBuilder(output_dir="data")


# =========================
# Вспомогательные функции
# =========================
def safe_edit_message(chat_id, message_id, text):
    try:
        bot.edit_message_text(
            text[:3900],
            chat_id,
            message_id,
            parse_mode="Markdown"
        )
    except Exception:
        bot.edit_message_text(
            text[:3900],
            chat_id,
            message_id
        )


def build_refresh_keyboard(symbol=None):
    keyboard = InlineKeyboardMarkup()
    if symbol:
        keyboard.add(InlineKeyboardButton("🔄 Обновить анализ", callback_data=f"refresh:{symbol}"))
    else:
        keyboard.add(InlineKeyboardButton("🔄 Обновить анализ", callback_data="refresh"))
    return keyboard


def parse_analyze_command(text: str):
    """
    Поддерживает:
    /analyze AAPL
    /analyze@BotName AAPL
    """
    if not text:
        return None

    parts = text.strip().split()
    if len(parts) < 2:
        return None

    command = parts[0]
    symbol = parts[1].upper().strip()

    if "@" in command:
        command = command.split("@")[0]

    if command != "/analyze":
        return None

    return symbol


def parse_compare_command(text: str):
    """
    Поддерживает:
    /compare AAPL MSFT
    /compare@BotName AAPL MSFT
    """
    if not text:
        return None, None

    parts = text.strip().split()
    if len(parts) < 3:
        return None, None

    command = parts[0]
    symbol_a = parts[1].upper().strip()
    symbol_b = parts[2].upper().strip()

    if "@" in command:
        command = command.split("@")[0]

    if command != "/compare":
        return None, None

    return symbol_a, symbol_b


# =========================
# Команды
# =========================
@bot.message_handler(commands=["start"])
def start(message):
    text = """
🤖 *Финансовый Бот*

Привет! Бот загружает реальные рыночные данные, анализирует новостной фон и формирует краткий отчет через локальную LLM.

*Команды:*
/analyze AAPL - Анализ выбранного тикера
/compare AAPL MSFT - Сравнение двух тикеров за 30 дней
/help - Помощь

⚠️ *Важно:* Только образовательный анализ.
    """
    bot.reply_to(message, text, parse_mode="Markdown")


@bot.message_handler(commands=["help"])
def help_cmd(message):
    text = """
📚 *Помощь*

*Доступные команды:*
/start - Приветствие
/help - Эта справка
/analyze AAPL - Анализ выбранного тикера
/compare AAPL MSFT - Сравнение двух тикеров за 30 дней

*Примеры:*
`/analyze TSLA`
`/analyze BTC-USD`
`/compare AAPL MSFT`
`/compare TSLA NVDA`

*Что делает бот:*
- загружает рыночные данные
- считает технические показатели
- получает новости
- оценивает новостной фон
- формирует текст анализа через локальную модель
- строит график сравнения двух тикеров

⚠️ Анализ не является инвестиционной рекомендацией.
    """
    bot.reply_to(message, text, parse_mode="Markdown")


@bot.message_handler(commands=["analyze"])
def analyze(message):
    try:
        symbol = parse_analyze_command(message.text)

        if not symbol:
            bot.reply_to(
                message,
                "Использование:\n"
                "/analyze AAPL\n\n"
                "Формат: /analyze <ТИКЕР>\n\n"
                "Примеры:\n"
                "/analyze TSLA\n"
                "/analyze NVDA\n"
                "/analyze BTC-USD"
            )
            return

        bot.send_chat_action(message.chat.id, "typing")
        status = bot.send_message(message.chat.id, f"🔍 Загружаю данные и провожу анализ {symbol}...")

        technical_row = data_loader.get_symbol_market_data(symbol)

        if technical_row is None:
            safe_edit_message(
                message.chat.id,
                status.message_id,
                f"❌ Не удалось загрузить рыночные данные по {symbol}."
            )
            return

        technical_data = {
            "rsi": technical_row.get("rsi", 50),
            "sma_50": technical_row.get("sma_50", 0),
            "sma_200": technical_row.get("sma_200", 0),
            "close": technical_row.get("close", 0),
            "volume": technical_row.get("volume", 0),
            "high": technical_row.get("high", 0),
            "low": technical_row.get("low", 0),
        }

        news_titles = data_loader.get_news_for_symbol(symbol)
        sentiment_data = sentiment_analyzer.analyze(news_titles)

        prompt = llm_manager.build_prompt(
            symbol=symbol,
            technical_data=technical_data,
            sentiment_data=sentiment_data,
            news_titles=news_titles
        )

        analysis = llm_manager.generate_analysis(prompt)

        safe_edit_message(
            message.chat.id,
            status.message_id,
            analysis
        )

        bot.send_message(
            message.chat.id,
            f"📅 Актуально на: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}",
            reply_markup=build_refresh_keyboard(symbol)
        )

    except Exception as e:
        logger.error(f"Error in /analyze: {e}", exc_info=True)
        bot.send_message(message.chat.id, f"❌ Ошибка: {e}")


@bot.message_handler(commands=["compare"])
def compare(message):
    try:
        symbol_a, symbol_b = parse_compare_command(message.text)

        if not symbol_a or not symbol_b:
            bot.reply_to(
                message,
                "Использование:\n"
                "/compare AAPL MSFT\n\n"
                "Формат: /compare <ТИКЕР_A> <ТИКЕР_B>\n\n"
                "Примеры:\n"
                "/compare TSLA NVDA\n"
                "/compare BTC-USD ETH-USD"
            )
            return

        if symbol_a == symbol_b:
            bot.reply_to(message, "❌ Нужно указать два разных тикера.")
            return

        bot.send_chat_action(message.chat.id, "upload_photo")
        status = bot.send_message(
            message.chat.id,
            f"📈 Строю сравнение {symbol_a} vs {symbol_b} за 30 дней..."
        )

        df = data_loader.get_comparison_data(symbol_a, symbol_b, days=30)

        if df is None or df.empty:
            safe_edit_message(
                message.chat.id,
                status.message_id,
                "❌ Не удалось загрузить данные для сравнения."
            )
            return

        chart_path = chart_builder.build_comparison_chart(df, symbol_a, symbol_b)
        summary = chart_builder.build_summary(df, symbol_a, symbol_b)

        safe_edit_message(
            message.chat.id,
            status.message_id,
            f"✅ Сравнение {symbol_a} vs {symbol_b} готово."
        )

        with open(chart_path, "rb") as photo:
            bot.send_photo(
                message.chat.id,
                photo,
                caption=summary[:1000]
            )

    except Exception as e:
        logger.error(f"Error in /compare: {e}", exc_info=True)
        bot.send_message(message.chat.id, f"❌ Ошибка в /compare: {e}")


@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    try:
        if call.data.startswith("refresh:"):
            symbol = call.data.split(":", 1)[1].strip().upper()

            class FakeMessage:
                def __init__(self, chat_id, text):
                    self.chat = type("obj", (object,), {"id": chat_id})
                    self.text = text

            fake_message = FakeMessage(call.message.chat.id, f"/analyze {symbol}")
            analyze(fake_message)
            bot.answer_callback_query(call.id, f"Анализ {symbol} обновлен")
            return

        if call.data == "refresh":
            bot.answer_callback_query(call.id, "Обновление без тикера недоступно")
            return

    except Exception as e:
        logger.error(f"Callback error: {e}", exc_info=True)
        bot.answer_callback_query(call.id, "❌ Ошибка обновления")


@bot.message_handler(func=lambda message: True)
def echo(message):
    bot.reply_to(message, "Отправьте /help для списка команд")


# =========================
# Запуск
# =========================
if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("🚀 Запуск финансового бота")
    print("=" * 50)

    try:
        me = bot.get_me()
        print(f"✅ Бот: @{me.username}")
        print(f"📝 Имя: {me.first_name}")
        print("👉 Бот готов к работе")
        print("⏸️ Нажмите Ctrl+C для остановки\n")

        while True:
            try:
                bot.infinity_polling(
                    timeout=20,
                    long_polling_timeout=20,
                    skip_pending=True
                )
            except KeyboardInterrupt:
                raise
            except Exception as e:
                logger.error(f"Polling error: {e}", exc_info=True)
                print(f"⚠️ Ошибка polling: {e}")
                print("Перезапуск через 5 секунд...")
                time.sleep(5)

    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
