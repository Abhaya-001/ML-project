import sys
import os
import pandas as pd
sys.path.append('c:/Users/ABHAYA/Desktop/financial_advisor')
from utils.stock_utils import fetch_stock_data, get_stock_info

ticker = "BTC-USD"
df = fetch_stock_data(ticker, period="1y")
print(df.head())
print(df.tail())
