# bot.py
import telebot
from telebot.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
import logging
import sys
import os
from datetime import datetime

# Импортируем наши модули
from config import Config
from data_loader import DataLoader
from sentiment_analyzer import SentimentAnalyzer
from llm_manager import LLMManager

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f"{Config.LOGS_DIR}/bot.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Создаем необходимые папки
os.makedirs(Config.DATA_DIR, exist_ok=True)
os.makedirs(Config.LOGS_DIR, exist_ok=True)

class FinancialBot:
    def __init__(self):
        logger.info("Initializing bot...")
        
        # Проверяем наличие токена
        if not Config.TELEGRAM_TOKEN:
            logger.error("TELEGRAM_TOKEN not found in .env file!")
            print("❌ Ошибка: TELEGRAM_TOKEN не найден в файле .env")
            print("Пожалуйста, создайте бота у @BotFather и добавьте токен в .env")
            sys.exit(1)
        
        # Инициализация компонентов
        self.bot = telebot.TeleBot(Config.TELEGRAM_TOKEN)
        self.data_loader = DataLoader()
        self.sentiment_analyzer = SentimentAnalyzer()
        self.llm_manager = LLMManager()
        
        # Регистрируем обработчики
        self.setup_handlers()
        
        logger.info("Bot initialized successfully")
    
    def setup_handlers(self):
        """Регистрация всех обработчиков команд"""
        
        @self.bot.message_handler(commands=['start'])
        def start(message: Message):
            welcome = """
🤖 *Financial Analysis Bot*

Привет! Я анализирую рыночные данные и новости с помощью AI.

*Команды:*
/analyze - Полный анализ рынка
/help - Помощь
/about - О боте

⚠️ *Предупреждение:* Бот предоставляет только образовательный анализ, не инвестиционные рекомендации.
            """
            self.bot.reply_to(message, welcome, parse_mode='Markdown')
        
        @self.bot.message_handler(commands=['help'])
        def help_cmd(message: Message):
            help_text = """
📚 *Помощь*

*Что я умею:*
• Анализировать технические индикаторы (RSI, SMA)
• Оценивать новостной фон через AI
• Генерировать понятные отчеты на русском языке

*Как использовать:*
Просто отправь команду /analyze

*Что я анализирую:*
- RSI (индекс относительной силы)
- Скользящие средние
- Объемы торгов
- Новостной фон
- Рыночные настроения

*Важно:*
Я не даю рекомендаций по покупке/продаже. Все решения принимайте самостоятельно.
            """
            self.bot.reply_to(message, help_text, parse_mode='Markdown')
        
        @self.bot.message_handler(commands=['about'])
        def about(message: Message):
            about_text = """
ℹ️ *О боте*

*Версия:* 1.0.0
*Технологии:* Python, TeleBot API, Hugging Face
*LLM слой:* Генерация естественно-языковых объяснений

*Цель:* Предоставление образовательного анализа рынка
*Ограничение:* Не является финансовым советом

*Разработчик:* Создан для обучения работе с LLM в Telegram ботах

📊 *Данные:* Используются тестовые данные для демонстрации
            """
            self.bot.reply_to(message, about_text, parse_mode='Markdown')
        
        @self.bot.message_handler(commands=['analyze'])
        def analyze(message: Message):
            self.send_analysis(message)
        
        @self.bot.message_handler(func=lambda message: True)
        def echo_all(message: Message):
            """Ответ на любые другие сообщения"""
            self.bot.reply_to(
                message,
                "🤔 Я понимаю только команды: /analyze, /help, /about\n\nОтправь /help для списка команд."
            )
        
        @self.bot.callback_query_handler(func=lambda call: True)
        def handle_callback(call):
            if call.data == 'refresh':
                # Создаем объект сообщения для повторного анализа
                class FakeMessage:
                    def __init__(self, chat_id):
                        self.chat = type('obj', (object,), {'id': chat_id})
                
                fake_msg = FakeMessage(call.message.chat.id)
                self.send_analysis(fake_msg)
                self.bot.answer_callback_query(call.id, "Анализ обновлен!")
    
    def send_analysis(self, message):
        """Отправка анализа пользователю"""
        try:
            # Показываем индикатор печати
            self.bot.send_chat_action(message.chat.id, 'typing')
            
            # Отправляем сообщение о начале анализа
            status_msg = self.bot.send_message(
                message.chat.id,
                "🔍 Загружаю данные и провожу анализ...\n\n⏳ Это может занять 10-20 секунд."
            )
            
            # 1. Загружаем данные
            market_data = self.data_loader.load_market_data()
            
            if market_data is None or market_data.empty:
                self.bot.edit_message_text(
                    "❌ Не удалось загрузить рыночные данные. Попробуйте позже.",
                    message.chat.id,
                    status_msg.message_id
                )
                return
            
            # Берем первый символ для анализа
            first_symbol = market_data.iloc[0]
            symbol = first_symbol.get('symbol', 'Unknown')
            
            # 2. Получаем технические данные
            technical_data = {
                'rsi': first_symbol.get('rsi', 50),
                'sma_50': first_symbol.get('sma_50', 0),
                'sma_200': first_symbol.get('sma_200', 0),
                'close': first_symbol.get('close', 0),
                'volume': first_symbol.get('volume', 0),
                'high': first_symbol.get('high', 0),
                'low': first_symbol.get('low', 0)
            }
            
            # 3. Получаем новости
            news_titles = self.data_loader.get_news_for_symbol(symbol)
            
            # 4. Анализ сентимента
            sentiment_data = self.sentiment_analyzer.analyze(news_titles)
            
            # 5. Генерация анализа через LLM
            prompt = self.llm_manager.build_prompt(
                symbol, technical_data, sentiment_data, news_titles
            )
            analysis = self.llm_manager.generate_analysis(prompt)
            
            # Обновляем сообщение с результатом
            self.bot.edit_message_text(
                analysis,
                message.chat.id,
                status_msg.message_id,
                parse_mode='Markdown'
            )
            
            # Добавляем кнопку обновления
            keyboard = InlineKeyboardMarkup()
            keyboard.add(InlineKeyboardButton("🔄 Обновить анализ", callback_data="refresh"))
            
            self.bot.send_message(
                message.chat.id,
                f"📊 *Актуально на:* {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}",
                parse_mode='Markdown',
                reply_markup=keyboard
            )
            
            # Сохраняем в историю
            self.save_to_history(symbol, technical_data, sentiment_data, analysis)
            
            logger.info(f"Analysis sent for {symbol} to user {message.chat.id}")
            
        except Exception as e:
            logger.error(f"Error in send_analysis: {e}", exc_info=True)
            self.bot.send_message(
                message.chat.id,
                f"❌ Произошла ошибка: {str(e)}\n\nПожалуйста, попробуйте позже или отправьте /help для помощи."
            )
    
    def save_to_history(self, symbol, technical, sentiment, analysis):
        """Сохранение анализа в историю"""
        import pandas as pd
        
        history_file = Config.HISTORY_FILE
        
        new_record = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'symbol': symbol,
            'rsi': technical['rsi'],
            'price': technical['close'],
            'sentiment_label': sentiment['label'],
            'sentiment_score': sentiment['score'],
            'analysis': analysis[:500]  # Сохраняем начало анализа
        }
        
        try:
            if os.path.exists(history_file):
                df = pd.read_csv(history_file)
                df = pd.concat([df, pd.DataFrame([new_record])], ignore_index=True)
            else:
                df = pd.DataFrame([new_record])
            
            df.to_csv(history_file, index=False)
            logger.info(f"Saved analysis for {symbol} to history")
        except Exception as e:
            logger.error(f"Error saving to history: {e}")
    
    def run(self):
        """Запуск бота"""
        logger.info("Starting bot polling...")
        print("🤖 Бот запущен! Нажмите Ctrl+C для остановки.")
        print(f"📱 Найдите бота в Telegram: @{self.bot.get_me().username}")
        
        try:
            self.bot.infinity_polling(timeout=60, long_polling_timeout=60)
        except KeyboardInterrupt:
            logger.info("Bot stopped by user")
            print("\n👋 Бот остановлен")
        except Exception as e:
            logger.error(f"Bot polling error: {e}")
            sys.exit(1)

# Точка входа
if __name__ == '__main__':
    bot = FinancialBot()
    bot.run()
