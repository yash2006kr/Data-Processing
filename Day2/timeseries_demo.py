import pandas as pd
import numpy as np
from datetime import date,time,datetime, timezone

today = datetime(2026,11,27)
print(f"Today's date is: {today}")
current_date = date(2026,11,27)
current_time = time(15,2,10)
current_datetime = datetime.combine(current_date, current_time)
print(f"Current date and time is: {current_datetime}")

print(datetime.now())
print(datetime.now(timezone.utc))
print(datetime.now().date())
print(datetime.now().time())

print(pd,pd.Timestamp('2026-11-27'))
print(pd.Timestamp('2026-11-27 15:10:00'))
print(pf.Teimestamp('15:10:00'))