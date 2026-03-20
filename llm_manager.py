# llm_manager.py
import logging
import random
from datetime import datetime

logger = logging.getLogger(__name__)

class LLMManager:
    def __init__(self):
        self.model_type = "mock"  # Можно заменить на "openai" или "local"
        
        # Если используете OpenAI, раскомментируйте:
        # import openai
        # openai.api_key = Config.OPENAI_API_KEY
    
    def build_prompt(self, symbol, technical_data, sentiment_data, news_titles):
        """Построение промпта для LLM"""
        
        # Форматируем числовые значения
        rsi = technical_data.get('rsi', 50)
        sma_50 = technical_data.get('sma_50', 0)
        price = technical_data.get('close', 0)
        volume = technical_data.get('volume', 0)
        
        # Форматируем новости
        news_text = ""
        for i, title in enumerate(news_titles[:3], 1):
            news_text += f"{i}. {title}\n"
        
        if not news_text:
            news_text = "Нет доступных новостей за последний период.\n"
        
        prompt = f"""Analyze this market data:

Symbol: {symbol}
RSI: {rsi:.2f}
SMA_50: ${sma_50:.2f}
Price: ${price:.2f}
Volume: {volume:,.0f}
Sentiment: {sentiment_data['label']} (score: {sentiment_data['score']:.2f})

Recent News:
{news_text}

Provide analysis with:
1. Current market condition (2-3 sentences)
2. Key technical signals (2 bullet points)
3. Sentiment context from news
4. Possible scenarios: bullish/bearish/neutral with brief reasoning
5. Risk factors to watch

Format for mobile reading. Use emojis. Keep under 300 words.
Respond in Russian.

⚠️ Important: This is educational analysis only, not investment advice."""
        
        return prompt
    
    def generate_analysis(self, prompt):
        """Генерация анализа через LLM"""
        try:
            # Если у вас есть OpenAI API, раскомментируйте этот блок:
            # response = openai.ChatCompletion.create(
            #     model="gpt-3.5-turbo",
            #     messages=[
            #         {"role": "system", "content": "You are a financial analyst providing educational content only. Never give direct buy/sell advice."},
            #         {"role": "user", "content": prompt}
            #     ],
            #     max_tokens=500,
            #     temperature=0.7
            # )
            # return response.choices[0].message.content
            
            # Пока используем заглушку
            return self._mock_generate(prompt)
            
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            return "⚠️ Ошибка при генерации анализа. Попробуйте позже."
    
    def _mock_generate(self, prompt):
        """Заглушка для тестирования без реальной LLM"""
        
        # Извлекаем символ из промпта
        symbol = "акции"
        for line in prompt.split('\n'):
            if line.startswith("Symbol:"):
                symbol = line.split(":")[1].strip()
                break
        
        # Извлекаем RSI
        rsi = 50
        for line in prompt.split('\n'):
            if line.startswith("RSI:"):
                try:
                    rsi = float(line.split(":")[1].strip())
                except:
                    pass
                break
        
        # Генерируем анализ в зависимости от RSI
        if rsi > 70:
            technical_signal = "RSI указывает на перекупленность рынка, возможна коррекция"
            scenario = "🐻 Медвежий: Высокая вероятность коррекции в ближайшие сессии"
        elif rsi < 30:
            technical_signal = "RSI указывает на перепроданность, возможен отскок"
            scenario = "🐂 Бычий: Потенциал для восстановления после перепродажи"
        else:
            technical_signal = "RSI находится в нейтральной зоне, тренд не определен"
            scenario = "⚖️ Нейтральный: Консолидация в текущем диапазоне"
        
        return f"""
📊 *Анализ {symbol}*

1️⃣ *Текущая рыночная ситуация*
Рынок демонстрирует признаки консолидации после недавнего движения. Цена находится вблизи ключевых уровней, что указывает на возможный выбор направления в ближайшие сессии. Объемы торгов остаются в средних значениях, что говорит об отсутствии сильного импульса.

2️⃣ *Ключевые технические сигналы*
• {technical_signal}
• Цена торгуется выше SMA 50, что может рассматриваться как умеренно бычий сигнал

3️⃣ *Новостной фон*
Согласно последним новостям, рыночные настроения остаются смешанными. Инвесторы оценивают макроэкономические данные и корпоративные отчеты. Новостной фон не оказывает значительного влияния на краткосрочную динамику.

4️⃣ *Возможные сценарии*
{scenario}
• При пробое ключевых уровней возможно ускорение движения в направлении пробоя
• При отсутствии новых драйверов вероятно сохранение текущего диапазона

5️⃣ *Риски для наблюдения*
• Волатильность может возрасти перед выходом важных макроэкономических данных
• Следите за объемами торгов - их снижение может указывать на отсутствие уверенности у участников рынка
• Внешние факторы (геополитика, новости регуляторов) могут оказать неожиданное влияние

⚠️ *Важно:* Данный анализ носит образовательный характер и не является инвестиционной рекомендацией. Все инвестиционные решения принимайте самостоятельно после консультации с финансовым советником.
        """
