import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import json

_USD_INR_CACHE = {"rate": None}


def get_usd_inr_rate() -> float:
    """Spot USD/INR from Yahoo (USDINR=X). Cached per process with fallback."""
    if _USD_INR_CACHE["rate"] is not None:
        return float(_USD_INR_CACHE["rate"])
    try:
        t = yf.Ticker("USDINR=X")
        h = t.history(period="5d")
        if h is not None and not h.empty and "Close" in h.columns:
            rate = float(h["Close"].iloc[-1])
            _USD_INR_CACHE["rate"] = rate
            return rate
    except Exception:
        pass
    _USD_INR_CACHE["rate"] = 83.0
    return 83.0


def ohlc_scale(df: pd.DataFrame, factor: float) -> pd.DataFrame:
    """Multiply OHLC (and Close-dependent columns if present) by factor."""
    if df is None or factor == 1.0:
        return df
    out = df.copy()
    for col in ("Open", "High", "Low", "Close"):
        if col in out.columns:
            out[col] = out[col] * factor
    return out


def plotly_axis_style(*, x_title: str = "Date", y_title: str = "Price (₹)"):
    """Distinct axis colors: teal (X) vs violet (Y) for readability."""
    return {
        "xaxis": {
            "title": {"text": x_title, "font": {"color": "#0d9488", "size": 13}},
            "tickfont": {"color": "#0f766e"},
            "gridcolor": "rgba(13, 148, 136, 0.22)",
            "linecolor": "rgba(13, 148, 136, 0.65)",
            "showgrid": True,
            "showline": True,
            "mirror": True,
        },
        "yaxis": {
            "title": {"text": y_title, "font": {"color": "#6d28d9", "size": 13}},
            "tickfont": {"color": "#7c3aed"},
            "gridcolor": "rgba(109, 40, 217, 0.2)",
            "linecolor": "rgba(109, 40, 217, 0.65)",
            "showgrid": True,
            "showline": True,
            "mirror": True,
        },
    }


def fetch_stock_data(ticker: str, period: str = "1y") -> pd.DataFrame:
    """Fetch stock data using yfinance."""
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period=period)
        if df.empty:
            return None
        df.reset_index(inplace=True)
        df['Date'] = pd.to_datetime(df['Date'])
        return df
    except Exception as e:
        print(f"Error fetching stock data: {e}")
        return None


def get_stock_info(ticker: str) -> dict:
    """Get stock metadata and financial info."""
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        return {
            "name": info.get("longName", ticker),
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "market_cap": info.get("marketCap", 0),
            "pe_ratio": info.get("trailingPE", None),
            "52w_high": info.get("fiftyTwoWeekHigh", None),
            "52w_low": info.get("fiftyTwoWeekLow", None),
            "dividend_yield": info.get("dividendYield", None),
            "beta": info.get("beta", None),
            "current_price": info.get("currentPrice", info.get("regularMarketPrice", None)),
            "currency": info.get("currency", "USD"),
        }
    except Exception:
        return {}


def create_candlestick_chart(df: pd.DataFrame, ticker: str) -> str:
    """Create Yahoo Finance-style Mountain chart with area fill."""
    fig = go.Figure()

    # Clean data: Replace 0.0 with NaN, then drop NaNs so Plotly doesn't plot 0s
    df['Close'] = df['Close'].replace(0, pd.NA)
    valid_df = df.dropna(subset=['Close'])

    if valid_df.empty:
        return fig.to_json()

    close = valid_df['Close']
    dates = valid_df['Date']
    
    # Get previous close for reference line
    prev_close = float(close.iloc[0])
    current_price = float(close.iloc[-1])

    # Mountain line with area fill
    fig.add_trace(go.Scatter(
        x=dates,
        y=close,
        mode='lines',
        name=ticker,
        line=dict(color='#00d4aa', width=1.8),
        fill='tozeroy',
        fillgradient=dict(type='vertical', colorscale=[[0, 'rgba(0, 212, 170, 0.0)'], [1, 'rgba(0, 212, 170, 0.35)']]),
        hovertemplate='₹%{y:,.2f}<extra></extra>',
        connectgaps=True, # Prevents broken lines across missing data
    ))

    # Current price dot
    fig.add_trace(go.Scatter(
        x=[dates.iloc[-1]],
        y=[current_price],
        mode='markers',
        marker=dict(color='#00d4aa', size=7),
        showlegend=False,
        hoverinfo='skip',
    ))

    # Previous close dashed line
    fig.add_hline(
        y=prev_close,
        line_dash='dash',
        line_color='rgba(148, 163, 184, 0.4)',
        line_width=1,
        annotation_text=f'₹{prev_close:,.2f}',
        annotation_position='right',
        annotation_font=dict(color='#94a3b8', size=10),
    )

    # Current price label
    fig.add_annotation(
        x=dates.iloc[-1], 
        y=current_price,
        text=f' ₹{current_price:,.2f}',
        showarrow=False,
        font=dict(color='#00d4aa', size=11, family='DM Sans'),
        xanchor='left',
        bgcolor='rgba(0,212,170,0.15)',
        bordercolor='#00d4aa',
        borderwidth=1,
        borderpad=3,
    )

    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(15,20,40,0.85)',
        font=dict(color='#c8d6e5', family='DM Sans'),
        height=420,
        margin=dict(l=0, r=65, t=10, b=0),
        showlegend=False,
        hovermode='x unified',
        xaxis=dict(
            showgrid=False,
            showline=False,
            tickfont=dict(color='#64748b', size=11),
            type='date',
            rangeselector=dict(
                buttons=[
                    dict(count=1, label='1D', step='day', stepmode='backward'),
                    dict(count=5, label='5D', step='day', stepmode='backward'),
                    dict(count=1, label='1M', step='month', stepmode='backward'),
                    dict(count=6, label='6M', step='month', stepmode='backward'),
                    dict(count=1, label='YTD', step='year', stepmode='todate'),
                    dict(count=1, label='1Y', step='year', stepmode='backward'),
                    dict(count=5, label='5Y', step='year', stepmode='backward'),
                    dict(step='all', label='All'),
                ],
                bgcolor='rgba(15,20,40,0.9)',
                activecolor='rgba(0,212,170,0.25)',
                bordercolor='rgba(100,116,139,0.3)',
                borderwidth=1,
                font=dict(color='#94a3b8', size=11),
                x=0, y=1.08,
            ),
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor='rgba(100,116,139,0.12)',
            showline=False,
            tickfont=dict(color='#64748b', size=11),
            side='right',
            tickformat=',.2f',
            rangemode='normal', # THIS FIXES THE CHART DROPPING TO ZERO
            autorange=True,
            fixedrange=False,
        ),
        xaxis_rangeslider_visible=False,
    )

    return fig.to_json()


def calculate_piotroski_score(ticker: str, inr_scale: float = 1.0) -> dict:
    """Calculate Piotroski F-Score for a stock."""
    try:
        stock = yf.Ticker(ticker)
        financials = stock.financials
        balance_sheet = stock.balance_sheet
        cash_flow = stock.cashflow

        if financials is None or financials.empty:
            return {"score": None, "error": "Financial data not available"}

        score = 0
        details = {}

        # Helper to safely get value
        def safe_get(df, row, col=0):
            try:
                return float(df.loc[row].iloc[col])
            except Exception:
                return None

        # --- PROFITABILITY ---
        net_income = safe_get(financials, 'Net Income')
        total_assets = safe_get(balance_sheet, 'Total Assets')
        roa = (net_income / total_assets) if net_income and total_assets else None

        # F1: ROA > 0
        f1 = 1 if roa and roa > 0 else 0
        score += f1
        details['F1 ROA > 0'] = {'value': f"{roa:.4f}" if roa else "N/A", 'pass': bool(f1)}

        # F2: Operating Cash Flow > 0
        ocf = safe_get(cash_flow, 'Operating Cash Flow')
        f2 = 1 if ocf and ocf > 0 else 0
        score += f2
        ocf_show = (ocf * inr_scale) if ocf else None
        details['F2 Positive OCF'] = {'value': f"₹{ocf_show:,.0f}" if ocf_show else "N/A", 'pass': bool(f2)}

        # F3: ROA improving (current vs previous year)
        net_income_prev = safe_get(financials, 'Net Income', 1)
        total_assets_prev = safe_get(balance_sheet, 'Total Assets', 1)
        roa_prev = (net_income_prev / total_assets_prev) if net_income_prev and total_assets_prev else None
        f3 = 1 if (roa and roa_prev and roa > roa_prev) else 0
        score += f3
        details['F3 ROA Improving'] = {'value': f"{roa:.4f} vs {roa_prev:.4f}" if roa and roa_prev else "N/A", 'pass': bool(f3)}

        # F4: Accruals (OCF/TA > ROA)
        f4 = 1 if (ocf and total_assets and roa and (ocf / total_assets) > roa) else 0
        score += f4
        details['F4 Low Accruals'] = {'value': f"OCF/TA={ocf/total_assets:.4f}" if ocf and total_assets else "N/A", 'pass': bool(f4)}

        # --- LEVERAGE & LIQUIDITY ---
        long_term_debt = safe_get(balance_sheet, 'Long Term Debt')
        long_term_debt_prev = safe_get(balance_sheet, 'Long Term Debt', 1)
        lev = (long_term_debt / total_assets) if long_term_debt and total_assets else None
        lev_prev = (long_term_debt_prev / total_assets_prev) if long_term_debt_prev and total_assets_prev else None
        f5 = 1 if (lev and lev_prev and lev < lev_prev) else 0
        score += f5
        details['F5 Lower Leverage'] = {'value': f"{lev:.4f}" if lev else "N/A", 'pass': bool(f5)}

        # F6: Current ratio improving
        current_assets = safe_get(balance_sheet, 'Current Assets')
        current_liabilities = safe_get(balance_sheet, 'Current Liabilities')
        current_ratio = (current_assets / current_liabilities) if current_assets and current_liabilities else None
        current_assets_prev = safe_get(balance_sheet, 'Current Assets', 1)
        current_liabilities_prev = safe_get(balance_sheet, 'Current Liabilities', 1)
        current_ratio_prev = (current_assets_prev / current_liabilities_prev) if current_assets_prev and current_liabilities_prev else None
        f6 = 1 if (current_ratio and current_ratio_prev and current_ratio > current_ratio_prev) else 0
        score += f6
        details['F6 Better Liquidity'] = {'value': f"{current_ratio:.2f}" if current_ratio else "N/A", 'pass': bool(f6)}

        # F7: No share dilution (shares outstanding not increased)
        shares = safe_get(balance_sheet, 'Common Stock')
        shares_prev = safe_get(balance_sheet, 'Common Stock', 1)
        f7 = 1 if (shares and shares_prev and shares <= shares_prev) else 1  # default pass if no data
        score += f7
        details['F7 No Dilution'] = {'value': "Pass" if f7 else "Fail", 'pass': bool(f7)}

        # --- OPERATING EFFICIENCY ---
        gross_profit = safe_get(financials, 'Gross Profit')
        revenue = safe_get(financials, 'Total Revenue')
        gross_margin = (gross_profit / revenue) if gross_profit and revenue else None
        gross_profit_prev = safe_get(financials, 'Gross Profit', 1)
        revenue_prev = safe_get(financials, 'Total Revenue', 1)
        gross_margin_prev = (gross_profit_prev / revenue_prev) if gross_profit_prev and revenue_prev else None
        f8 = 1 if (gross_margin and gross_margin_prev and gross_margin > gross_margin_prev) else 0
        score += f8
        details['F8 Better Gross Margin'] = {'value': f"{gross_margin:.4f}" if gross_margin else "N/A", 'pass': bool(f8)}

        # F9: Asset turnover improving
        asset_turnover = (revenue / total_assets) if revenue and total_assets else None
        asset_turnover_prev = (revenue_prev / total_assets_prev) if revenue_prev and total_assets_prev else None
        f9 = 1 if (asset_turnover and asset_turnover_prev and asset_turnover > asset_turnover_prev) else 0
        score += f9
        details['F9 Better Asset Turnover'] = {'value': f"{asset_turnover:.4f}" if asset_turnover else "N/A", 'pass': bool(f9)}

        rating = "Strong" if score >= 7 else ("Moderate" if score >= 4 else "Weak")
        return {"score": score, "max": 9, "rating": rating, "details": details}

    except Exception as e:
        return {"score": None, "error": str(e)}


def calculate_technical_indicators(df: pd.DataFrame) -> dict:
    """Calculate basic technical indicators."""
    if df is None or df.empty:
        return {}

    close = df['Close']
    latest = close.iloc[-1]
    prev = close.iloc[-2] if len(close) > 1 else latest
    change_pct = ((latest - prev) / prev) * 100

    # RSI
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    rsi_val = round(float(rsi.iloc[-1]), 2)

    # MACD
    ema12 = close.ewm(span=12).mean()
    ema26 = close.ewm(span=26).mean()
    macd = ema12 - ema26
    signal = macd.ewm(span=9).mean()
    macd_signal = "Bullish" if float(macd.iloc[-1]) > float(signal.iloc[-1]) else "Bearish"

    # Bollinger Bands
    ma20 = close.rolling(20).mean()
    std20 = close.rolling(20).std()
    upper_bb = ma20 + (2 * std20)
    lower_bb = ma20 - (2 * std20)

    bb_position = "Overbought" if latest > float(upper_bb.iloc[-1]) else (
        "Oversold" if latest < float(lower_bb.iloc[-1]) else "Normal")

    return {
        "current_price": round(float(latest), 2),
        "change_pct": round(float(change_pct), 2),
        "rsi": rsi_val,
        "rsi_signal": "Overbought" if rsi_val > 70 else ("Oversold" if rsi_val < 30 else "Neutral"),
        "macd_signal": macd_signal,
        "bb_position": bb_position,
        "volume": int(df['Volume'].iloc[-1]) if 'Volume' in df else 0,
        "avg_volume": int(df['Volume'].mean()) if 'Volume' in df else 0,
    }
