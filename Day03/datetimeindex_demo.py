import pandas as pd
dtindex = pd.date_range(start='2026-01-01', end=None, periods=5, freq='MS', tz=None)
print(dtindex)

prange = pd.period_range(start='2026-01-02', end='2026-10-31', periods=None, freq='M')
for i in prange:
    print(f"Start time: {i.start_time}, End time: {i.end_time}")
