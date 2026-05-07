import numpy as np
from sklearn.tree import DecisionTreeClassifier
import pandas as pd

# ─── Training data ────────────────────────────────────────────────────────────
# Features: [risk(0-2), duration(0-2), liquidity(0-2), tax_pref(0-1)]
# Risk:      0=Low, 1=Medium, 2=High
# Duration:  0=Short(<1yr), 1=Medium(1-5yr), 2=Long(>5yr)
# Liquidity: 0=Low, 1=Medium, 2=High
# Tax:       0=Tax saving, 1=No preference

TRAINING_DATA = [
    # [risk, duration, liquidity, tax] → portfolio_index
    [0, 0, 2, 0], [0, 0, 2, 1],   # 0: Very Conservative
    [0, 1, 1, 0], [0, 1, 1, 1],   # 1: Conservative
    [0, 2, 0, 0], [0, 2, 0, 1],   # 1: Conservative
    [1, 0, 2, 0], [1, 0, 2, 1],   # 2: Balanced
    [1, 1, 1, 0], [1, 1, 1, 1],   # 2: Balanced
    [1, 2, 1, 0], [1, 2, 0, 1],   # 3: Growth
    [2, 0, 1, 1], [2, 0, 2, 1],   # 2: Balanced (high risk but short term)
    [2, 1, 1, 0], [2, 1, 1, 1],   # 3: Growth
    [2, 2, 0, 0], [2, 2, 0, 1],   # 4: Aggressive
]

LABELS = [0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 2, 2, 3, 3, 4, 4]

# ─── Portfolio definitions ────────────────────────────────────────────────────
PORTFOLIOS = {
    0: {
        "name": "Very Conservative",
        "description": "Capital preservation with minimal risk. Ideal for short-term goals or risk-averse investors.",
        "color": "#00d4aa",
        "allocations": [
            {"type": "Government Bonds", "pct": 40, "examples": "Government Securities, Treasury Bills", "icon": "🏛️"},
            {"type": "Fixed Deposits", "pct": 30, "examples": "Bank FDs, Post Office Deposits", "icon": "🏦"},
            {"type": "Liquid Funds", "pct": 20, "examples": "Money Market Funds, Overnight Funds", "icon": "💧"},
            {"type": "Gold", "pct": 10, "examples": "Sovereign Gold Bonds, Gold ETF", "icon": "🥇"},
        ],
        "alternatives": ["PPF", "NSC", "Senior Citizen Savings Scheme"],
        "expected_return": "6-8%",
        "risk_level": "Very Low",
    },
    1: {
        "name": "Conservative",
        "description": "Steady growth with low volatility. Suitable for medium-term goals with capital safety.",
        "color": "#74b9ff",
        "allocations": [
            {"type": "Debt Mutual Funds", "pct": 35, "examples": "Short Duration Funds, Banking & PSU Funds", "icon": "📊"},
            {"type": "Large Cap Stocks", "pct": 25, "examples": "Nifty 50, Blue-chip companies", "icon": "📈"},
            {"type": "Government Bonds", "pct": 25, "examples": "G-Secs, SDL, RBI Bonds", "icon": "🏛️"},
            {"type": "Gold", "pct": 15, "examples": "Gold ETF, Sovereign Gold Bond", "icon": "🥇"},
        ],
        "alternatives": ["ELSS with lock-in", "Balanced Advantage Funds", "NPS"],
        "expected_return": "8-11%",
        "risk_level": "Low",
    },
    2: {
        "name": "Balanced",
        "description": "Optimal risk-return trade-off. Diversified across asset classes for medium-long term wealth creation.",
        "color": "#ffd32a",
        "allocations": [
            {"type": "Equity Mutual Funds", "pct": 40, "examples": "Flexi Cap, Multi Cap Funds", "icon": "📈"},
            {"type": "Stocks", "pct": 20, "examples": "Large & Mid Cap mix", "icon": "💹"},
            {"type": "Debt Funds", "pct": 25, "examples": "Corporate Bond Funds", "icon": "📊"},
            {"type": "Gold & Commodities", "pct": 15, "examples": "Gold ETF, Silver ETF", "icon": "🥇"},
        ],
        "alternatives": ["Hybrid Funds", "REITs", "Index Funds"],
        "expected_return": "11-14%",
        "risk_level": "Medium",
    },
    3: {
        "name": "Growth",
        "description": "Higher returns with moderate-high risk. For investors with longer horizons and risk appetite.",
        "color": "#fd79a8",
        "allocations": [
            {"type": "Equity Stocks", "pct": 45, "examples": "Mid & Small Cap stocks", "icon": "💹"},
            {"type": "Equity Mutual Funds", "pct": 30, "examples": "Small Cap, Sectoral Funds", "icon": "📈"},
            {"type": "Real Estate/REITs", "pct": 15, "examples": "REITs, Real Estate Funds", "icon": "🏠"},
            {"type": "Crypto (small)", "pct": 10, "examples": "Bitcoin, Ethereum (regulated)", "icon": "₿"},
        ],
        "alternatives": ["Momentum Funds", "Global ETFs", "Angel Investing"],
        "expected_return": "14-18%",
        "risk_level": "High",
    },
    4: {
        "name": "Aggressive",
        "description": "Maximum growth potential with high volatility. Only for experienced investors with long horizons.",
        "color": "#ff4757",
        "allocations": [
            {"type": "Direct Stocks", "pct": 50, "examples": "Small Cap, Micro Cap stocks", "icon": "📊"},
            {"type": "Sectoral/Thematic Funds", "pct": 20, "examples": "Tech, Pharma, EV Funds", "icon": "🚀"},
            {"type": "Alternative Investments", "pct": 20, "examples": "Crypto, Commodities, Derivatives", "icon": "⚡"},
            {"type": "International Stocks", "pct": 10, "examples": "US/Global market ETFs", "icon": "🌍"},
        ],
        "alternatives": ["PMS (Portfolio Management Services)", "AIF", "Startup Equity"],
        "expected_return": "18-25%+",
        "risk_level": "Very High",
    }
}

# Train the model
_model = DecisionTreeClassifier(random_state=42)
_model.fit(TRAINING_DATA, LABELS)


def get_recommendation(risk: str, duration: str, liquidity: str, tax_pref: str) -> dict:
    """Generate investment recommendation using Decision Tree."""
    risk_map = {"low": 0, "medium": 1, "high": 2}
    duration_map = {"short": 0, "medium": 1, "long": 2}
    liquidity_map = {"low": 0, "medium": 1, "high": 2}
    tax_map = {"yes": 0, "no": 1}

    features = [
        risk_map.get(risk.lower(), 1),
        duration_map.get(duration.lower(), 1),
        liquidity_map.get(liquidity.lower(), 1),
        tax_map.get(tax_pref.lower(), 1),
    ]

    portfolio_idx = int(_model.predict([features])[0])
    portfolio = PORTFOLIOS[portfolio_idx]

    return {
        "portfolio": portfolio,
        "inputs": {
            "risk": risk,
            "duration": duration,
            "liquidity": liquidity,
            "tax_pref": tax_pref
        }
    }
