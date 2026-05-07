import pandas as pd
import numpy as np
import plotly.graph_objects as go
from utils.stock_utils import plotly_axis_style

try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False


def forecast_stock(df: pd.DataFrame, periods: int = 30, ticker: str = "") -> dict:
    """Forecast stock prices using Prophet or fallback linear regression."""
    if df is None or df.empty or len(df) < 30:
        return {"error": "Insufficient data for forecasting"}

    if PROPHET_AVAILABLE:
        return _prophet_forecast(df, periods, ticker)
    else:
        return _linear_forecast(df, periods, ticker)


def _prophet_forecast(df: pd.DataFrame, periods: int, ticker: str) -> dict:
    """Use Facebook Prophet for forecasting."""
    try:
        prophet_df = df[['Date', 'Close']].copy()
        prophet_df.columns = ['ds', 'y']
        prophet_df['ds'] = pd.to_datetime(prophet_df['ds']).dt.tz_localize(None)

        model = Prophet(
            daily_seasonality=False,
            weekly_seasonality=True,
            yearly_seasonality=True,
            changepoint_prior_scale=0.05,
        )
        model.fit(prophet_df)

        future = model.make_future_dataframe(periods=periods)
        forecast = model.predict(future)

        last_actual = float(prophet_df['y'].iloc[-1])
        last_forecast = float(forecast['yhat'].iloc[-1])
        change_pct = ((last_forecast - last_actual) / last_actual) * 100

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=prophet_df['ds'], y=prophet_df['y'],
            mode='lines', name='Historical',
            line=dict(color='#00d4aa', width=2)
        ))
        fig.add_trace(go.Scatter(
            x=forecast['ds'].tail(periods + 5),
            y=forecast['yhat'].tail(periods + 5),
            mode='lines', name='Forecast',
            line=dict(color='#ffd32a', width=2, dash='dash')
        ))
        fig.add_trace(go.Scatter(
            x=pd.concat([forecast['ds'].tail(periods + 5), forecast['ds'].tail(periods + 5).iloc[::-1]]),
            y=pd.concat([forecast['yhat_upper'].tail(periods + 5), forecast['yhat_lower'].tail(periods + 5).iloc[::-1]]),
            fill='toself', fillcolor='rgba(255,211,42,0.1)',
            line=dict(color='rgba(255,255,255,0)'),
            name='Confidence Band'
        ))

        fig.update_layout(
            title=f'{ticker} {periods}-Day Forecast',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(15,20,40,0.8)',
            font=dict(color='#c8d6e5', family='DM Sans'),
            height=380,
            margin=dict(l=10, r=10, t=40, b=10),
            **plotly_axis_style(x_title="Date", y_title="Price (₹)"),
        )

        return {
            "chart": fig.to_json(),
            "current_price": round(last_actual, 2),
            "predicted_price": round(last_forecast, 2),
            "change_pct": round(change_pct, 2),
            "method": "Prophet"
        }
    except Exception as e:
        return _linear_forecast(df, periods, ticker)


def _linear_forecast(df: pd.DataFrame, periods: int, ticker: str) -> dict:
    """Fallback: simple linear regression forecast."""
    try:
        from sklearn.linear_model import LinearRegression

        close = df['Close'].values
        X = np.arange(len(close)).reshape(-1, 1)
        y = close

        model = LinearRegression()
        model.fit(X, y)

        future_X = np.arange(len(close), len(close) + periods).reshape(-1, 1)
        predictions = model.predict(future_X)

        future_dates = pd.date_range(start=df['Date'].iloc[-1], periods=periods + 1, freq='B')[1:]

        last_actual = float(close[-1])
        last_forecast = float(predictions[-1])
        change_pct = ((last_forecast - last_actual) / last_actual) * 100

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df['Date'], y=df['Close'],
            mode='lines', name='Historical',
            line=dict(color='#00d4aa', width=2)
        ))
        fig.add_trace(go.Scatter(
            x=future_dates, y=predictions,
            mode='lines', name='Forecast (Linear)',
            line=dict(color='#ffd32a', width=2, dash='dash')
        ))

        fig.update_layout(
            title=f'{ticker} {periods}-Day Forecast',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(15,20,40,0.8)',
            font=dict(color='#c8d6e5', family='DM Sans'),
            height=380,
            margin=dict(l=10, r=10, t=40, b=10),
            **plotly_axis_style(x_title="Date", y_title="Price (₹)"),
        )

        return {
            "chart": fig.to_json(),
            "current_price": round(last_actual, 2),
            "predicted_price": round(last_forecast, 2),
            "change_pct": round(change_pct, 2),
            "method": "Linear Regression"
        }
    except Exception as e:
        return {"error": str(e)}
