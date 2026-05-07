import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
import yfinance as yf
from utils.stock_utils import get_usd_inr_rate, plotly_axis_style


def fetch_gold_data(period: str = "2y") -> pd.DataFrame:
    """Fetch gold futures data from yfinance."""
    try:
        gold = yf.Ticker("GC=F")
        df = gold.history(period=period)
        if df.empty:
            # Try alternative gold ETF
            gold = yf.Ticker("GLD")
            df = gold.history(period=period)
        df.reset_index(inplace=True)
        df['Date'] = pd.to_datetime(df['Date'])
        return df
    except Exception as e:
        print(f"Error fetching gold data: {e}")
        return None


def predict_gold_prices(df: pd.DataFrame, future_days: int = 30) -> dict:
    """Predict gold prices using linear regression with feature engineering."""
    if df is None or len(df) < 30:
        return {"error": "Insufficient gold data"}

    try:
        usd_inr = get_usd_inr_rate()
        close = df['Close'].values * usd_inr
        n = len(close)

        # Feature engineering
        X = []
        y = []
        window = 10

        for i in range(window, n):
            features = [
                np.mean(close[i-window:i]),       # Moving average
                np.std(close[i-window:i]),         # Volatility
                close[i-1],                         # Lag 1
                close[i-5] if i >= 5 else close[0], # Lag 5
                close[i-10],                        # Lag 10
                i,                                  # Time trend
            ]
            X.append(features)
            y.append(close[i])

        X = np.array(X)
        y = np.array(y)

        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        model = LinearRegression()
        model.fit(X_scaled, y)

        # Predict future prices
        future_prices = []
        last_closes = list(close[-window:])

        for i in range(future_days):
            feat = [
                np.mean(last_closes[-window:]),
                np.std(last_closes[-window:]),
                last_closes[-1],
                last_closes[-5] if len(last_closes) >= 5 else last_closes[0],
                last_closes[-10] if len(last_closes) >= 10 else last_closes[0],
                n + i,
            ]
            feat_scaled = scaler.transform([feat])
            pred = float(model.predict(feat_scaled)[0])
            future_prices.append(pred)
            last_closes.append(pred)

        future_dates = pd.date_range(start=df['Date'].iloc[-1], periods=future_days + 1, freq='B')[1:]

        # Build chart
        fig = go.Figure()

        hist_inr = df['Close'].tail(120).values * usd_inr
        # Historical
        fig.add_trace(go.Scatter(
            x=df['Date'].tail(120), y=hist_inr,
            mode='lines', name='Historical Gold Price',
            line=dict(color='#ffd32a', width=2),
            fill='tozeroy', fillcolor='rgba(255,211,42,0.05)'
        ))

        # Predicted
        fig.add_trace(go.Scatter(
            x=future_dates, y=future_prices,
            mode='lines+markers', name='Predicted Price',
            line=dict(color='#00d4aa', width=2, dash='dash'),
            marker=dict(size=4)
        ))

        # Connect historical to forecast
        last_close_inr = float(df['Close'].iloc[-1]) * usd_inr
        fig.add_trace(go.Scatter(
            x=[df['Date'].iloc[-1], future_dates[0]],
            y=[last_close_inr, future_prices[0]],
            mode='lines', showlegend=False,
            line=dict(color='#00d4aa', width=2, dash='dash')
        ))

        fig.update_layout(
            title='Gold Price History & Forecast (INR)',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(15,20,40,0.8)',
            font=dict(color='#c8d6e5', family='DM Sans'),
            height=400,
            margin=dict(l=10, r=10, t=40, b=10),
            legend=dict(bgcolor='rgba(0,0,0,0.3)'),
            **plotly_axis_style(x_title="Date", y_title="Gold price (₹ / troy oz)"),
        )

        current = round(float(close[-1]), 2)
        predicted_end = round(float(future_prices[-1]), 2)
        change_pct = round(((predicted_end - current) / current) * 100, 2)

        # Key stats
        week_pred = round(float(future_prices[4]), 2) if len(future_prices) >= 5 else predicted_end
        month_pred = predicted_end
        yearly_high = round(float(df['High'].max()) * usd_inr, 2)
        yearly_low = round(float(df['Low'].min()) * usd_inr, 2)

        return {
            "chart": fig.to_json(),
            "current_price": current,
            "predicted_7d": week_pred,
            "predicted_30d": month_pred,
            "change_pct": change_pct,
            "yearly_high": yearly_high,
            "yearly_low": yearly_low,
            "trend": "Bullish 📈" if change_pct > 0 else "Bearish 📉"
        }

    except Exception as e:
        return {"error": str(e)}
