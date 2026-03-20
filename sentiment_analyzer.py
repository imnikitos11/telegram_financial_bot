# sentiment_analyzer.py
import requests
import logging
from config import Config

logger = logging.getLogger(__name__)

class SentimentAnalyzer:
    def __init__(self):
        self.api_url = "https://api-inference.huggingface.co/models/cardiffnlp/twitter-roberta-base-sentiment"
        self.headers = {"Authorization": f"Bearer {Config.HF_API_TOKEN}"}
    
    def analyze(self, texts):
        """Анализ настроений для списка текстов"""
        if not texts:
            logger.warning("No texts provided for sentiment analysis")
            return {'label': 'NEUTRAL', 'score': 0.5, 'details': []}
        
        sentiments = []
        
        for text in texts[:5]:  # Ограничиваем количество
            try:
                # Если нет токена HF, используем заглушку
                if not Config.HF_API_TOKEN:
                    logger.warning("No HF token, using mock sentiment")
                    sentiments.append(self._mock_sentiment(text))
                    continue
                
                payload = {"inputs": text[:512]}  # Ограничение длины
                response = requests.post(self.api_url, headers=self.headers, json=payload, timeout=10)
                
                if response.status_code == 200:
                    result = response.json()
                    if result and isinstance(result, list) and len(result) > 0:
                        best = max(result[0], key=lambda x: x['score'])
                        sentiments.append({
                            'label': best['label'],
                            'score': best['score']
                        })
                    else:
                        sentiments.append({'label': 'NEUTRAL', 'score': 0.5})
                else:
                    logger.error(f"HF API error: {response.status_code}")
                    sentiments.append(self._mock_sentiment(text))
                    
            except Exception as e:
                logger.error(f"Sentiment analysis error: {e}")
                sentiments.append(self._mock_sentiment(text))
        
        # Агрегируем результаты
        if sentiments:
            avg_score = sum(s['score'] for s in sentiments) / len(sentiments)
            # Определяем общий сентимент
            if avg_score > 0.6:
                label = "POSITIVE"
            elif avg_score < 0.4:
                label = "NEGATIVE"
            else:
                label = "NEUTRAL"
            
            return {
                'label': label,
                'score': avg_score,
                'details': sentiments
            }
        
        return {'label': 'NEUTRAL', 'score': 0.5, 'details': []}
    
    def _mock_sentiment(self, text):
        """Заглушка для анализа сентимента"""
        # Простая имитация: ищем ключевые слова
        positive_words = ['announces', 'jump', 'exceeds', 'record', 'high', 'growth']
        negative_words = ['investigation', 'decline', 'drop', 'loss', 'concern']
        
        text_lower = text.lower()
        
        pos_count = sum(1 for word in positive_words if word in text_lower)
        neg_count = sum(1 for word in negative_words if word in text_lower)
        
        if pos_count > neg_count:
            return {'label': 'POSITIVE', 'score': 0.7}
        elif neg_count > pos_count:
            return {'label': 'NEGATIVE', 'score': 0.3}
        else:
            return {'label': 'NEUTRAL', 'score': 0.5}
