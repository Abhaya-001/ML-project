import os
import requests
from dotenv import load_dotenv

load_dotenv()

NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")

MOCK_ARTICLES = [
    {"title": "RBI holds repo rate steady amid global uncertainty", "source": "Economic Times",
     "url": "#", "publishedAt": "2024-01-15", "description": "The Reserve Bank of India maintained its benchmark repo rate, signaling cautious optimism about inflation trajectory."},
    {"title": "Sensex surges 800 points on strong FII inflows", "source": "Mint",
     "url": "#", "publishedAt": "2024-01-14", "description": "Indian equity markets rallied sharply as foreign institutional investors poured money into blue-chip stocks."},
    {"title": "IT sector faces headwinds from US slowdown fears", "source": "Business Standard",
     "url": "#", "publishedAt": "2024-01-13", "description": "Indian IT companies warn of muted growth outlook as clients in the US delay discretionary spending."},
    {"title": "Gold prices hit record high on safe-haven demand", "source": "Livemint",
     "url": "#", "publishedAt": "2024-01-12", "description": "Gold surged to all-time highs globally as investors sought safety amid geopolitical tensions."},
    {"title": "SBI reports strong Q3 results, net profit up 35%", "source": "NDTV Profit",
     "url": "#", "publishedAt": "2024-01-11", "description": "State Bank of India posted robust quarterly earnings, beating analyst estimates on strong loan growth."},
    {"title": "Startup funding dries up as investors grow cautious", "source": "Inc42",
     "url": "#", "publishedAt": "2024-01-10", "description": "Indian startups raised significantly less funding in 2023 as global VC appetite declined sharply."},
]

def fetch_financial_news(query: str = "finance India", page_size: int = 10) -> list:
    """Fetch financial news from NewsAPI or return mock data."""
    if not NEWS_API_KEY or NEWS_API_KEY == "your_news_api_key_here":
        return MOCK_ARTICLES[:page_size]

    url = "https://newsapi.org/v2/everything"
    params = {
        "q": query,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": page_size,
        "apiKey": NEWS_API_KEY
    }
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        articles = resp.json().get("articles", [])
        return [
            {
                "title": a.get("title", ""),
                "source": a.get("source", {}).get("name", "Unknown"),
                "url": a.get("url", "#"),
                "publishedAt": (a.get("publishedAt", "")[:10] if a.get("publishedAt") else ""),
                "description": a.get("description", "")
            }
            for a in articles if a.get("title")
        ]
    except Exception as e:
        print(f"NewsAPI error: {e}")
        return MOCK_ARTICLES[:page_size]
