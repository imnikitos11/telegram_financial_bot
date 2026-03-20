# data_loader.py
import pandas as pd
import requests
import logging
from config import Config

logger = logging.getLogger(__name__)

class DataLoader:
    def __init__(self):
        self.market_data = None
        self.news_data = None
    
    def load_market_data(self):
        """Загрузка рыночных данных"""
        try:
            logger.info("Loading market data...")
            
            # ВРЕМЕННО: Создаем тестовые данные, если нет реального URL
            if Config.MARKET_DATA_URL == "https://raw.githubusercontent.com/your-repo/market_data.csv":
                logger.warning("Using mock market data. Please configure real data URL in config.py")
                return self._create_mock_market_data()
            
            self.market_data = pd.read_csv(Config.MARKET_DATA_URL)
            logger.info(f"Loaded {len(self.market_data)} market records")
            return self.market_data
            
        except Exception as e:
            logger.error(f"Error loading market data: {e}")
            logger.info("Falling back to mock data")
            return self._create_mock_market_data()
    
    def load_news_data(self):
        """Загрузка новостных данных"""
        try:
            logger.info("Loading news data...")
            
            if Config.NEWS_DATA_URL == "https://raw.githubusercontent.com/your-repo/news_data.csv":
                logger.warning("Using mock news data. Please configure real data URL in config.py")
                return self._create_mock_news_data()
            
            self.news_data = pd.read_csv(Config.NEWS_DATA_URL)
            logger.info(f"Loaded {len(self.news_data)} news articles")
            return self.news_data
            
        except Exception as e:
            logger.error(f"Error loading news data: {e}")
            logger.info("Falling back to mock data")
            return self._create_mock_news_data()
    
    def _create_mock_market_data(self):
        """Создание тестовых рыночных данных"""
        import numpy as np
        
        mock_data = pd.DataFrame({
            'symbol': ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA'],
            'close': [175.50, 140.25, 380.75, 145.30, 240.60],
            'high': [178.20, 142.10, 385.50, 147.80, 245.30],
            'low': [173.80, 139.50, 378.90, 143.50, 238.20],
            'volume': [55000000, 28000000, 32000000, 41000000, 89000000],
            'rsi': [52.3, 48.7, 55.2, 45.8, 62.4],
            'sma_50': [172.30, 141.50, 375.20, 144.80, 235.50],
            'sma_200': [165.20, 135.80, 360.40, 138.90, 220.30]
        })
        
        self.market_data = mock_data
        logger.info("Created mock market data")
        return self.market_data
    
    def _create_mock_news_data(self):
        """Создание тестовых новостей"""
        mock_news = pd.DataFrame({
            'symbol': ['AAPL', 'AAPL', 'GOOGL', 'MSFT', 'AAPL', 'TSLA', 'AMZN'],
            'title': [
                'Apple announces new iPhone with AI features',
                'Apple stock reaches all-time high after earnings',
                'Google launches new AI model, shares jump 5%',
                'Microsoft cloud revenue exceeds expectations',
                'Apple faces antitrust investigation in EU',
                'Tesla delivers record number of vehicles',
                'Amazon Prime membership hits new milestone'
            ],
            'date': pd.date_range(start='2024-01-01', periods=7, freq='D')
        })
        
        self.news_data = mock_news
        logger.info("Created mock news data")
        return self.news_data
    
    def get_news_for_symbol(self, symbol, limit=5):
        """Получить новости для конкретного символа"""
        if self.news_data is None:
            self.load_news_data()
        
        if self.news_data is None or self.news_data.empty:
            return []
        
        symbol_news = self.news_data[self.news_data['symbol'] == symbol]
        return symbol_news['title'].tolist()[:limit]
