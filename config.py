# config.py
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Токены для API
    TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN', '')
    HF_API_TOKEN = os.getenv('HF_API_TOKEN', '')
    
    # URL для загрузки данных (замените на реальные ссылки)
    MARKET_DATA_URL = "https://raw.githubusercontent.com/your-repo/market_data.csv"
    NEWS_DATA_URL = "https://raw.githubusercontent.com/your-repo/news_data.csv"
    
    # Настройки анализа
    MAX_NEWS_PER_SYMBOL = 5
    CACHE_TTL_HOURS = 1
    
    # Пути к файлам
    DATA_DIR = "data"
    LOGS_DIR = "logs"
    HISTORY_FILE = f"{DATA_DIR}/analysis_history.csv"
