import os
import json
import plotly.graph_objects as go
import numpy as np
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "finwise-secret-2025")


# ─── Dashboard ────────────────────────────────────────────────────────────────
@app.route("/")
def dashboard():
    from utils.stock_utils import fetch_stock_data, calculate_technical_indicators, get_usd_inr_rate

    usd_inr = get_usd_inr_rate()
    index_symbols = {"^GSPC", "^DJI"}
    inr_native = {"^NSEI"}

    market_data = []
    tickers = [
        ("^GSPC", "S&P 500"),
        ("^NSEI", "NIFTY 50"),
        ("AAPL", "Apple"),
        ("GC=F", "Gold"),
        ("BTC-USD", "Bitcoin"),
        ("^DJI", "Dow Jones"),
    ]
    for symbol, name in tickers:
        try:
            df = fetch_stock_data(symbol, period="5d")
            if df is not None and not df.empty:
                indicators = calculate_technical_indicators(df)
                raw_price = indicators.get("current_price", "N/A")
                change = indicators.get("change_pct", 0)
                if raw_price == "N/A":
                    market_data.append({"symbol": symbol, "name": name, "price": "N/A", "change": change, "price_mode": "na"})
                elif symbol in index_symbols:
                    market_data.append({
                        "symbol": symbol, "name": name, "price": float(raw_price), "change": change, "price_mode": "index",
                    })
                elif symbol in inr_native:
                    market_data.append({
                        "symbol": symbol, "name": name, "price": float(raw_price), "change": change, "price_mode": "inr",
                    })
                else:
                    market_data.append({
                        "symbol": symbol, "name": name, "price": round(float(raw_price) * usd_inr, 2), "change": change, "price_mode": "inr",
                    })
        except Exception:
            market_data.append({"symbol": symbol, "name": name, "price": "N/A", "change": 0, "price_mode": "na"})

    return render_template("dashboard.html", market_data=market_data)


# ─── Chatbot ─────────────────────────────────────────────────────────────────
@app.route("/chat")
def chat_page():
    return render_template("chatbot.html")


@app.route("/chat", methods=["POST"])
def chat():
    from utils.groq_api import get_ai_response
    data = request.get_json()
    query = data.get("message", "").strip()
    if not query:
        return jsonify({"success": False, "response": "Please enter a message."})
    try:
        result = get_ai_response(query)
        return jsonify({"success": True, "response": result})
    except Exception as e:
        return jsonify({"success": False, "response": f"Error: {str(e)}"})


# ─── Stock Analyzer ───────────────────────────────────────────────────────────
@app.route("/stock")
def stock_page():
    return render_template("stock.html")


@app.route("/stock/analyze", methods=["POST"])
def analyze_stock():
    from utils.stock_utils import (fetch_stock_data, get_stock_info,
                                    create_candlestick_chart, calculate_piotroski_score,
                                    calculate_technical_indicators, ohlc_scale, get_usd_inr_rate)
    from models.prophet_model import forecast_stock


    data = request.get_json()
    ticker = data.get("ticker", "AAPL").upper().strip()
    period = data.get("period", "1y")

    df = fetch_stock_data(ticker, period=period)
    if df is None:
        return jsonify({"error": f"Could not fetch data for {ticker}. Please check the ticker symbol."})

    info = get_stock_info(ticker)
    curr = (info.get("currency") or "USD").upper()
    usd_inr = get_usd_inr_rate() if curr != "INR" else 1.0
    df_inr = ohlc_scale(df, usd_inr)

    chart = create_candlestick_chart(df_inr, ticker)
    indicators = calculate_technical_indicators(df_inr)

    forecast = forecast_stock(df_inr, periods=30, ticker=ticker)

    piotroski = calculate_piotroski_score(ticker, inr_scale=usd_inr)

    if usd_inr != 1.0:
        scaled = dict(info)
        for key in ("market_cap", "52w_high", "52w_low", "current_price"):
            v = scaled.get(key)
            if v is not None and isinstance(v, (int, float)):
                scaled[key] = round(float(v) * usd_inr, 2)
        scaled["currency"] = "INR"
        info = scaled

    return jsonify({
        "chart": chart,
        "info": info,
        "indicators": indicators,
        "forecast": forecast,
        "piotroski": piotroski,
        "ticker": ticker,
        "display_currency": "INR",
    })


# ─── News Sentiment ───────────────────────────────────────────────────────────
@app.route("/news")
def news_page():
    return render_template("news.html")


@app.route("/news/analyze", methods=["POST"])
def analyze_news():
    from utils.news_api import fetch_financial_news
    from models.sentiment_model import analyze_news_batch, get_sentiment_summary

    try:
        data = request.get_json(silent=True) or {}
        query = data.get("query", "finance stock market")

        articles = fetch_financial_news(query=query, page_size=12)
        analyzed = analyze_news_batch(articles)
        summary = get_sentiment_summary(analyzed)

        return jsonify({"articles": analyzed, "summary": summary})
    except Exception as e:
        return jsonify({"articles": [], "summary": {}, "error": f"News analysis failed: {str(e)}"}), 500


# ─── Recommendation ───────────────────────────────────────────────────────────
@app.route("/recommend")
def recommend_page():
    return render_template("planner.html", active="recommend")


@app.route("/recommend/get", methods=["POST"])
def get_recommendation():
    from models.recommendation import get_recommendation
    data = request.get_json()
    result = get_recommendation(
        risk=data.get("risk", "medium"),
        duration=data.get("duration", "medium"),
        liquidity=data.get("liquidity", "medium"),
        tax_pref=data.get("tax_pref", "no"),
    )
    return jsonify(result)


# ─── Financial Planner ────────────────────────────────────────────────────────
@app.route("/planner")
def planner_page():
    return render_template("planner.html", active="planner")


@app.route("/planner/calculate", methods=["POST"])
def calculate_plan():
    data = request.get_json()
    try:
        salary = float(data.get("salary", 0))
        growth_rate = float(data.get("growth_rate", 5)) / 100
        invest_pct = float(data.get("invest_pct", 20)) / 100
        years = int(data.get("years", 10))
        annual_return = float(data.get("annual_return", 12)) / 100

        yearly_data = []
        total_invested = 0
        total_wealth = 0
        current_salary = salary * 12  # annual

        for yr in range(1, years + 1):
            annual_investment = current_salary * invest_pct
            total_invested += annual_investment
            total_wealth = (total_wealth + annual_investment) * (1 + annual_return)
            current_salary *= (1 + growth_rate)
            yearly_data.append({
                "year": yr,
                "invested": round(total_invested, 2),
                "wealth": round(total_wealth, 2),
                "returns": round(total_wealth - total_invested, 2),
            })

        # Build Plotly chart
        years_list = [d["year"] for d in yearly_data]
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=years_list, y=[d["invested"] for d in yearly_data],
            name="Total Invested", marker_color='rgba(116,185,255,0.8)'
        ))
        fig.add_trace(go.Bar(
            x=years_list, y=[d["returns"] for d in yearly_data],
            name="Returns", marker_color='rgba(0,212,170,0.8)'
        ))
        fig.add_trace(go.Scatter(
            x=years_list, y=[d["wealth"] for d in yearly_data],
            mode='lines+markers', name='Total Wealth',
            line=dict(color='#ffd32a', width=2),
            marker=dict(size=6)
        ))
        from utils.stock_utils import plotly_axis_style

        axis = plotly_axis_style(x_title="Year (projection)", y_title="Amount (₹)")
        fig.update_layout(
            title='Wealth Projection Over Time',
            barmode='stack',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(15,20,40,0.8)',
            font=dict(color='#c8d6e5', family='DM Sans'),
            height=380,
            margin=dict(l=10, r=10, t=40, b=10),
            legend=dict(bgcolor='rgba(0,0,0,0.3)'),
            **axis,
        )

        return jsonify({
            "chart": fig.to_json(),
            "summary": {
                "total_invested": round(total_invested, 2),
                "total_wealth": round(total_wealth, 2),
                "total_returns": round(total_wealth - total_invested, 2),
                "return_multiple": round(total_wealth / total_invested, 2) if total_invested > 0 else 0,
            },
            "yearly_data": yearly_data
        })
    except Exception as e:
        return jsonify({"error": str(e)})


# ─── Gold Predictor ───────────────────────────────────────────────────────────
@app.route("/gold")
def gold_page():
    return render_template("gold.html")


@app.route("/gold/predict", methods=["POST"])
def predict_gold():
    from models.gold_model import fetch_gold_data, predict_gold_prices
    from utils.groq_api import explain_gold_prediction

    data = request.get_json()
    future_days = int(data.get("days", 30))

    df = fetch_gold_data(period="2y")
    result = predict_gold_prices(df, future_days=future_days)

    if "error" not in result:
        explanation = explain_gold_prediction(
            result["current_price"],
            result["predicted_30d"],
            result["change_pct"]
        )
        result["explanation"] = explanation

    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
