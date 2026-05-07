import sys
import pandas as pd
import json

sys.path.append('c:/Users/ABHAYA/Desktop/financial_advisor')
from utils.stock_utils import create_candlestick_chart, fetch_stock_data

# Fetch data and create chart
df = fetch_stock_data("BTC-USD", period="1y")
json_str = create_candlestick_chart(df, "BTC-USD")

html = f"""
<html>
<head>
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
</head>
<body style="background: #0f1428;">
    <div id="chart" style="width:800px; height:500px;"></div>
    <script>
        const fig = {json_str};
        Plotly.newPlot('chart', fig.data, fig.layout);
    </script>
</body>
</html>
"""

with open("test_chart.html", "w", encoding="utf-8") as f:
    f.write(html)
print("Done")
