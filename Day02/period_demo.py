import pandas as pd

special_day = pd.Period('1973-7', freq="M")
print(special_day)
print(special_day.start_time)
print(special_day.end_time)
print(special_day2+2)