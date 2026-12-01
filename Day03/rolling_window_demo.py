import pandas as pd
from datetime import date, time, datetime
import matplotlib.pyplot as plt
import yfinance as yf
sec = yf.download(tickers=['005930.KS'], start='2026-01-01', end='2026-10-31', auto_adjust=False)
print(sec.head())
print(sec.info())
ma5 = sec['Adj Close'].rolling(window=5).mean()
ma5.head(10)
ma10 = sec['Adj Close'].rolling(window=10).mean()
ma60 = sec['Adj Close'].rolling(window=60).mean()
ma120 = sec['Adj Close'].rolling(window=120).mean()
close = sec['Adj Close']
plt.figure(figsize=(15,10))
plt.plot(close, label='close', linewidth=4)
plt.show()
plt.plot(ma5, label='5 window')
plt.show()
plt.plot(ma10, label='10 window')
plt.show()
plt.plot(ma60, label='60 window')
plt.show()
plt.plot(ma120, label='120 window')
plt.show()