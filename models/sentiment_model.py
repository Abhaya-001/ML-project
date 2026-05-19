import os
import re

# Optional BERT sentiment: disabled by default for fast/stable local startup.
# Enable only when runtime dependencies are ready by setting USE_BERT_SENTIMENT=true.
USE_BERT_SENTIMENT = os.getenv("USE_BERT_SENTIMENT", "false").lower() in {"1", "true", "yes", "on"}

if USE_BERT_SENTIMENT:
    try:
        from transformers import pipeline
        _sentiment_pipeline = pipeline(
            "sentiment-analysis",
            model="distilbert-base-uncased-finetuned-sst-2-english",
            max_length=512,
            truncation=True
        )
        BERT_AVAILABLE = True
    except Exception:
        BERT_AVAILABLE = False
        _sentiment_pipeline = None
else:
    BERT_AVAILABLE = False
    _sentiment_pipeline = None

# Rule-based fallback word lists
POSITIVE_WORDS = {
    'surge', 'gain', 'rise', 'rally', 'jump', 'soar', 'boom', 'bullish', 'profit',
    'growth', 'strong', 'beat', 'exceed', 'outperform', 'record', 'high', 'positive',
    'upgrade', 'buy', 'opportunity', 'recovery', 'upside', 'advance', 'improve',
    'revenue', 'earnings beat', 'dividend', 'innovation', 'breakthrough', 'success'
}

NEGATIVE_WORDS = {
    'fall', 'drop', 'decline', 'crash', 'plunge', 'sink', 'bearish', 'loss', 'weak',
    'miss', 'underperform', 'low', 'negative', 'downgrade', 'sell', 'risk', 'concern',
    'recession', 'layoff', 'bankruptcy', 'debt', 'crisis', 'fear', 'volatile', 'warning',
    'probe', 'lawsuit', 'fraud', 'downside', 'cut', 'deficit', 'inflation', 'tariff'
}


def analyze_sentiment(text: str) -> dict:
    """Analyze sentiment of a text string."""
    if not text or len(text.strip()) < 5:
        return {"label": "Neutral", "score": 0.5, "method": "rule-based"}

    if BERT_AVAILABLE and _sentiment_pipeline:
        return _bert_sentiment(text)
    return _rule_based_sentiment(text)


def _bert_sentiment(text: str) -> dict:
    """Use DistilBERT for sentiment classification."""
    try:
        # Truncate text to avoid token limit issues
        truncated = text[:500]
        result = _sentiment_pipeline(truncated)[0]
        label = result['label']
        score = result['score']

        # Map POSITIVE/NEGATIVE to our labels
        if label == 'POSITIVE':
            return {"label": "Positive", "score": round(score, 3), "method": "BERT"}
        elif label == 'NEGATIVE':
            return {"label": "Negative", "score": round(score, 3), "method": "BERT"}
        else:
            return {"label": "Neutral", "score": round(score, 3), "method": "BERT"}
    except Exception:
        return _rule_based_sentiment(text)


def _rule_based_sentiment(text: str) -> dict:
    """Rule-based sentiment using keyword matching."""
    text_lower = text.lower()
    words = set(re.findall(r'\b\w+\b', text_lower))

    pos_count = len(words.intersection(POSITIVE_WORDS))
    neg_count = len(words.intersection(NEGATIVE_WORDS))

    total = pos_count + neg_count
    if total == 0:
        return {"label": "Neutral", "score": 0.5, "method": "rule-based"}

    pos_ratio = pos_count / total
    neg_ratio = neg_count / total

    if pos_ratio > 0.6:
        score = 0.5 + (pos_ratio - 0.5) * 0.8
        return {"label": "Positive", "score": round(min(score, 0.99), 3), "method": "rule-based"}
    elif neg_ratio > 0.6:
        score = 0.5 + (neg_ratio - 0.5) * 0.8
        return {"label": "Negative", "score": round(min(score, 0.99), 3), "method": "rule-based"}
    else:
        return {"label": "Neutral", "score": 0.5, "method": "rule-based"}


def analyze_news_batch(articles: list) -> list:
    """Analyze sentiment for a batch of news articles."""
    results = []
    for article in articles:
        text = f"{article.get('title', '')} {article.get('description', '')}"
        sentiment = analyze_sentiment(text)
        results.append({
            **article,
            "sentiment": sentiment["label"],
            "sentiment_score": sentiment["score"],
            "method": sentiment["method"]
        })
    return results


def get_sentiment_summary(analyzed_articles: list) -> dict:
    """Compute aggregate sentiment stats."""
    if not analyzed_articles:
        return {}

    total = len(analyzed_articles)
    pos = sum(1 for a in analyzed_articles if a['sentiment'] == 'Positive')
    neg = sum(1 for a in analyzed_articles if a['sentiment'] == 'Negative')
    neu = total - pos - neg

    overall = "Bullish" if pos > neg * 1.5 else ("Bearish" if neg > pos * 1.5 else "Mixed")

    return {
        "total": total,
        "positive": pos,
        "negative": neg,
        "neutral": neu,
        "positive_pct": round(pos / total * 100),
        "negative_pct": round(neg / total * 100),
        "neutral_pct": round(neu / total * 100),
        "overall_sentiment": overall,
    }
