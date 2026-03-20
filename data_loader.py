import logging
from datetime import datetime

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


class DataLoader:
    def __init__(self, default_symbols=None):
        self.market_data = None
        self.news_data = None
        self.default_symbols = default_symbols or ["AAPL", "MSFT", "NVDA", "TSLA", "AMZN"]

    def load_market_data(self):
        """Загрузка реальных рыночных данных по списку тикеров"""
        try:
            logger.info("Loading real market data from yfinance...")

            rows = []
            for symbol in self.default_symbols:
                row = self.get_symbol_market_data(symbol)
                if row:
                    rows.append(row)

            if not rows:
                raise ValueError("No market data loaded for any symbol")

            self.market_data = pd.DataFrame(rows)
            logger.info(f"Loaded market data for {len(self.market_data)} symbols")
            return self.market_data

        except Exception as e:
            logger.error(f"Error loading market data: {e}", exc_info=True)
            return pd.DataFrame()

    def get_symbol_market_data(self, symbol):
        """Загрузка и расчет метрик по одному тикеру"""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period="1y", interval="1d", auto_adjust=False)

            if hist is None or hist.empty:
                logger.warning(f"No history for {symbol}")
                return None

            hist = hist.dropna().copy()

            if len(hist) < 30:
                logger.warning(f"Not enough history for {symbol}")
                return None

            hist["sma_50"] = hist["Close"].rolling(50).mean()
            hist["sma_200"] = hist["Close"].rolling(200).mean()
            hist["rsi"] = self._calculate_rsi(hist["Close"], period=14)

            last = hist.iloc[-1]

            return {
                "symbol": symbol,
                "close": float(last["Close"]) if pd.notna(last["Close"]) else 0.0,
                "high": float(last["High"]) if pd.notna(last["High"]) else 0.0,
                "low": float(last["Low"]) if pd.notna(last["Low"]) else 0.0,
                "volume": float(last["Volume"]) if pd.notna(last["Volume"]) else 0.0,
                "rsi": float(last["rsi"]) if pd.notna(last["rsi"]) else 50.0,
                "sma_50": float(last["sma_50"]) if pd.notna(last["sma_50"]) else 0.0,
                "sma_200": float(last["sma_200"]) if pd.notna(last["sma_200"]) else 0.0,
            }

        except Exception as e:
            logger.error(f"Error loading data for {symbol}: {e}", exc_info=True)
            return None

    def _calculate_rsi(self, series, period=14):
        """Расчет RSI"""
        delta = series.diff()

        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)

        avg_gain = gain.rolling(window=period, min_periods=period).mean()
        avg_loss = loss.rolling(window=period, min_periods=period).mean()

        rs = avg_gain / avg_loss.replace(0, pd.NA)
        rsi = 100 - (100 / (1 + rs))

        return rsi.fillna(50)

    def load_news_data(self):
        """Загрузка новостей по default_symbols"""
        try:
            logger.info("Loading news data from yfinance...")

            all_news = []

            for symbol in self.default_symbols:
                symbol_news = self._load_symbol_news(symbol)
                all_news.extend(symbol_news)

            if not all_news:
                logger.warning("No news loaded")
                self.news_data = pd.DataFrame(columns=["symbol", "title", "date"])
                return self.news_data

            self.news_data = pd.DataFrame(all_news)
            logger.info(f"Loaded {len(self.news_data)} news records")
            return self.news_data

        except Exception as e:
            logger.error(f"Error loading news data: {e}", exc_info=True)
            self.news_data = pd.DataFrame(columns=["symbol", "title", "date"])
            return self.news_data

    def _load_symbol_news(self, symbol, limit=10):
        """Загрузка новостей по одному тикеру"""
        try:
            ticker = yf.Ticker(symbol)
            raw_news = getattr(ticker, "news", None)

            if not raw_news:
                logger.warning(f"No news for {symbol}")
                return []

            items = []
            for article in raw_news[:limit]:
                title = article.get("title") or article.get("content", {}).get("title")
                published = article.get("providerPublishTime") or article.get("content", {}).get("pubDate")

                if not title:
                    continue

                parsed_date = self._parse_news_date(published)

                items.append({
                    "symbol": symbol,
                    "title": title,
                    "date": parsed_date
                })

            return items

        except Exception as e:
            logger.error(f"Error loading news for {symbol}: {e}", exc_info=True)
            return []

    def _parse_news_date(self, value):
        """Приведение даты новости к строке"""
        try:
            if value is None:
                return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if isinstance(value, (int, float)):
                return datetime.fromtimestamp(value).strftime("%Y-%m-%d %H:%M:%S")

            if isinstance(value, str):
                return value

            return str(value)

        except Exception:
            return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def get_news_for_symbol(self, symbol, limit=5):
        """Получить новости для конкретного тикера"""
        try:
            symbol_news = self._load_symbol_news(symbol, limit=max(limit, 10))

            if not symbol_news:
                return []

            df = pd.DataFrame(symbol_news)

            if df.empty or "title" not in df.columns:
                return []

            if "date" in df.columns:
                try:
                    df = df.sort_values("date", ascending=False)
                except Exception:
                    pass

            titles = df["title"].dropna().astype(str).drop_duplicates().tolist()
            return titles[:limit]

        except Exception as e:
            logger.error(f"Error getting news for {symbol}: {e}", exc_info=True)
            return []

    def get_comparison_data(self, symbol_a, symbol_b, days=30):
        """
        Возвращает DataFrame для сравнения двух тикеров.
        Колонки:
        date, A_close, B_close, A_norm, B_norm
        """
        try:
            logger.info(f"Loading comparison data for {symbol_a} and {symbol_b}")

            hist_a = yf.Ticker(symbol_a).history(period="3mo", interval="1d", auto_adjust=False)
            hist_b = yf.Ticker(symbol_b).history(period="3mo", interval="1d", auto_adjust=False)

            if hist_a is None or hist_a.empty:
                raise ValueError(f"Нет данных по {symbol_a}")

            if hist_b is None or hist_b.empty:
                raise ValueError(f"Нет данных по {symbol_b}")

            df_a = hist_a[["Close"]].copy().reset_index()
            df_b = hist_b[["Close"]].copy().reset_index()

            df_a = df_a.rename(columns={"Date": "date", "Close": "A_close"})
            df_b = df_b.rename(columns={"Date": "date", "Close": "B_close"})

            df = pd.merge(df_a, df_b, on="date", how="inner")
            df = df.dropna().copy()

            if df.empty:
                raise ValueError("После объединения не осталось общих дат")

            df = df.sort_values("date").tail(days).copy()

            if len(df) < 2:
                raise ValueError("Недостаточно данных для сравнения")

            a_base = df.iloc[0]["A_close"]
            b_base = df.iloc[0]["B_close"]

            df["A_norm"] = df["A_close"] / a_base * 100
            df["B_norm"] = df["B_close"] / b_base * 100

            return df[["date", "A_close", "B_close", "A_norm", "B_norm"]]

        except Exception as e:
            logger.error(f"Error loading comparison data: {e}", exc_info=True)
            return None
