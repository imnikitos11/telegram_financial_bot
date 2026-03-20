import os
import sys
import ssl
import certifi
import requests
import logging
from requests.adapters import HTTPAdapter
from dotenv import load_dotenv

import telebot
from telebot import apihelper

from data_loader import DataLoader
from chart_builder import ChartBuilder


# =========================
# Загрузка переменных
# =========================
load_dotenv()

TOKEN = os.getenv("TELEGRAM_TOKEN")
AUTO_CHAT_ID = os.getenv("AUTO_CHAT_ID")
AUTO_SYMBOL_A = os.getenv("AUTO_SYMBOL_A", "TSLA")
AUTO_SYMBOL_B = os.getenv("AUTO_SYMBOL_B", "MSFT")

if not TOKEN:
    print("❌ TELEGRAM_TOKEN не найден в .env")
    sys.exit(1)

if not AUTO_CHAT_ID:
    print("❌ AUTO_CHAT_ID не найден в .env")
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
# Инициализация
# =========================
bot = telebot.TeleBot(TOKEN)
data_loader = DataLoader()
chart_builder = ChartBuilder(output_dir="data")


# =========================
# Основная логика
# =========================
def send_auto_comparison():
    symbol_a = AUTO_SYMBOL_A.upper().strip()
    symbol_b = AUTO_SYMBOL_B.upper().strip()

    logger.info(f"Preparing auto comparison: {symbol_a} vs {symbol_b}")

    df = data_loader.get_comparison_data(symbol_a, symbol_b, days=30)
    if df is None or df.empty:
        raise ValueError("Не удалось загрузить данные для сравнения")

    chart_path = chart_builder.build_comparison_chart(df, symbol_a, symbol_b)
    summary = chart_builder.build_summary(df, symbol_a, symbol_b)

    caption = (
        f"🤖 Автоотправка\n\n"
        f"{summary}"
    )

    with open(chart_path, "rb") as photo:
        bot.send_photo(
            chat_id=AUTO_CHAT_ID,
            photo=photo,
            caption=caption[:1000]
        )

    logger.info("Auto comparison sent successfully")


if __name__ == "__main__":
    try:
        me = bot.get_me()
        logger.info(f"Bot @{me.username} started auto-report job")

        send_auto_comparison()
        print("✅ Автоотправка выполнена")

    except Exception as e:
        logger.error(f"Auto report failed: {e}", exc_info=True)
        print(f"❌ Ошибка автоотправки: {e}")
        sys.exit(1)
