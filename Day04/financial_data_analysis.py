from datetime import datetime
import matplotlib.pyplot as plt
import pandas as pd
import yfinance as yf


def get_stock_data(ticker, start, end):
    data = yf.download(ticker, start=start, end=end, auto_adjust=False)

    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    data = data.loc[:, ~data.columns.duplicated()]
    data = data.reset_index()
    data["Ticker"] = ticker
    return data


ticker = "DIS"
start = datetime(2026, 1, 2)
end = datetime.today()
d = get_stock_data(ticker, start, end)
print(d.head())
d = d.pivot(index="Date", columns="Ticker", values="Close")
print(d.head())

SPY = get_stock_data("SPY", start, end)
IYW = get_stock_data("IYW", start, end)
DBA = get_stock_data("DBA", start, end)
print(SPY.info())
SPY = SPY.reset_index().pivot(index="Date", columns="Ticker", values="Close")
IYW = IYW.reset_index().pivot(index="Date", columns="Ticker", values="Close")
DBA = DBA.reset_index().pivot(index="Date", columns="Ticker", values="Close")
stock = pd.concat([SPY, IYW, DBA], axis=1, join="outer")
print(stock.head())
plt.style.use('ggplot')
stock.plot(figsize=(20,10))
plt.show()

macro_stock = stock['2026-01-01':'2026-11-30']
plt.style.use('ggplot')
macro_stock.plot(figsize=(20,10))
plt.show()

x = macro_stock.index
s_y = macro_stock[['SPY']]
i_y = macro_stock[['IYW']]
d_b = macro_stock[['DBA']]
fig, axs = plt.subplots(1, 3, figsize=(15, 5))
axs[0].plot(x, s_y)
axs[1].plot(x, i_y)
axs[2].plot(x, d_b)
for ax in axs:
    ax.tick_params(axis='x', rotation=45)
fig.suptitle("Macro Stock Prices")
plt.show()
df = macro_stock.reset_index()
fig, top_grid = plt.subplots(figsize=(12, 8))
for ticker in ["SPY", "IYW", "DBA"]:
    top_grid.plot(df["Date"], df[ticker], label=ticker)
top_grid.legend()
plt.tight_layout()
plt.show()



print(stock.head())
print(stock['SPY'])
print(stock['SPY'].shift(1))
spy_pc = stock["SPY"].pct_change() * 100
print(spy_pc)
spy_pc.plot()
plt.show()

spy_pc.iloc[0] = 0
plt.hist(spy_pc, bins=50)
plt.show()

stock_daily_pc = (stock - stock.shift(1)) / stock.shift(1) * 100
print(stock_daily_pc.head())
stock_d_cr = stock_daily_pc.plot(figsize=(20,10))
print (stock_d_cr)
stock_d_cr.plot (figsize=(20,10))
plt.show()
df_corr = stock_daily_pc.corr()
# Correlation
plt.imshow(df_corr, cmap='hot', interpolation='none')
plt.colorbar()
plt.xticks (range(len(df_corr)), df_corr.columns)
plt.yticks(range(len(df_corr)), df_corr.columns)
plt.gcf().set_size_inches(10, 10)
plt. show()

plt.scatter(df_corr.SPY, df_corr.DBA)
plt.show()