import logging
import requests

logger = logging.getLogger(__name__)


class LLMManager:
    def __init__(self, model="qwen2.5:7b", base_url="http://127.0.0.1:11434"):
        self.model = model
        self.base_url = base_url.rstrip("/")

    def build_prompt(self, symbol, technical_data, sentiment_data, news_titles):
        rsi = technical_data.get("rsi", 50)
        sma_50 = technical_data.get("sma_50", 0)
        sma_200 = technical_data.get("sma_200", 0)
        price = technical_data.get("close", 0)
        volume = technical_data.get("volume", 0)
        high = technical_data.get("high", 0)
        low = technical_data.get("low", 0)

        news_block = ""
        for i, title in enumerate(news_titles[:5], 1):
            news_block += f"{i}. {title}\n"

        if not news_block:
            news_block = "Нет значимых новостей.\n"

        prompt = f"""
System:
Ты - осторожный финансовый аналитик, который готовит исключительно образовательный анализ рынка.
Твоя задача - объяснять рыночную ситуацию, а не давать инвестиционные советы.

Строгие правила:
- Никогда не давай прямых рекомендаций: запрещены формулировки «покупать», «продавать», «открывать позицию», «входить», «шортить», «лонговать».
- Никогда не обещай рост, падение или гарантированный исход.
- Используй вероятностные и осторожные формулировки: «может указывать», «способно сигнализировать», «вероятен сценарий», «данные не исключают».
- Если сигналы слабые, смешанные или противоречивые - прямо укажи это.
- Если новостной фон слабый или нейтральный - скажи об этом явно.
- Не преувеличивай значение одного индикатора.
- Не делай категоричных выводов без достаточных оснований.
- Пиши кратко, структурированно и понятно.
- Ответ должен быть удобен для чтения в Telegram.
- Допустимы умеренные эмодзи, но без перегруза.

User:
Проанализируй следующие рыночные данные.

Инструмент: {symbol}
Таймфрейм: 1D

Технические данные:
- RSI: {rsi:.2f}
- SMA 50: {sma_50:.2f}
- SMA 200: {sma_200:.2f}
- Цена: {price:.2f}
- High: {high:.2f}
- Low: {low:.2f}
- Объем: {volume:,.0f}

Сентимент:
- Метка: {sentiment_data.get('label', 'neutral')}
- Оценка: {sentiment_data.get('score', 0):.2f}

Последние новости:
{news_block}

Сформируй ответ строго на русском языке и строго в этой структуре:

📊 Анализ {symbol}

1️⃣ Текущая ситуация
2-3 предложения. Кратко опиши общую картину рынка.
Укажи, выглядит ли ситуация нейтральной, умеренно позитивной, умеренно негативной или смешанной.
Если данных недостаточно для сильного вывода - скажи это.

2️⃣ Технические сигналы
Ровно 2 пункта.
Каждый пункт должен быть коротким и опираться на данные.
Можно использовать RSI, цену относительно SMA 50 и SMA 200, диапазон high-low, объем.

3️⃣ Новостной фон
1-2 предложения.
Кратко объясни, поддерживает ли новостной фон движение, выглядит ли он нейтральным или создает неопределенность.

4️⃣ Сценарии
Дай 3 сценария:
🐂 Бычий: кратко
🐻 Медвежий: кратко
⚖️ Нейтральный: кратко

Для каждого сценария укажи условие или логику, при которой он возможен.
Не используй язык рекомендаций.

5️⃣ Риски
Дай 2-3 коротких пункта.
Это должны быть реальные факторы неопределенности: слабость сигнала, смешанные данные, волатильность, реакция на новости, поведение около средних и т.д.

Дополнительные ограничения:
- Не более 300 слов.
- Не используй длинные абзацы.
- Не повторяй одни и те же мысли разными словами.
- Не пиши общие фразы без привязки к данным.
- Не используй английский язык в ответе.
- Не используй дисклеймер длиннее одной строки.

Последняя строка ответа должна быть ровно такой:
⚠️ Данный материал носит исключительно образовательный характер и не является инвестиционной рекомендацией.
"""
        return prompt.strip()

    def generate_analysis(self, prompt):
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.35,
                "top_p": 0.9,
                "num_predict": 420,
                "repeat_penalty": 1.1
            }
        }

        try:
            response = requests.post(url, json=payload, timeout=180)
            response.raise_for_status()
            data = response.json()

            result = data.get("response", "").strip()
            if not result:
                return "⚠️ LLM вернула пустой ответ."

            return self._clean_response(result)

        except requests.exceptions.ConnectionError:
            logger.error("Cannot connect to Ollama", exc_info=True)
            return "⚠️ Не удалось подключиться к Ollama. Проверь, что запущен `ollama serve`."

        except requests.exceptions.Timeout:
            logger.error("Ollama timeout", exc_info=True)
            return "⚠️ LLM отвечает слишком долго. Попробуйте позже."

        except Exception as e:
            logger.error(f"LLM generation error: {e}", exc_info=True)
            return f"⚠️ Ошибка генерации анализа: {str(e)}"

    def _clean_response(self, text):
        cleaned = text.replace("\r\n", "\n").strip()

        bad_phrases = [
            "покупать",
            "продавать",
            "открывать позицию",
            "входить в позицию",
            "лонг",
            "шорт"
        ]

        lowered = cleaned.lower()
        for phrase in bad_phrases:
            if phrase in lowered:
                cleaned += (
                    "\n\n⚠️ Данный текст автоматически скорректирован: "
                    "в ответе не должны содержаться прямые инвестиционные рекомендации."
                )
                break

        if len(cleaned) > 3900:
            cleaned = cleaned[:3900] + "\n\n...текст сокращен"

        return cleaned
