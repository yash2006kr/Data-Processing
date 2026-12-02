from pathlib import Path
import pandas as pd
dataset_path = Path(__file__).resolve().with_name("DCOILWTICO.csv")
df = pd.read_csv(dataset_path)
print(df.head())
print(df.tail())
print(df.info())

df['N_DATE'] = pd.to_datetime(df['observation_date'])
print(df.head())
print(df.tail())

df = df.drop(['observation_date'],axis=1)
print(df.head())
df.set_index('N_DATE',inplace=True)
print(df.head())
print(df['2026-05-01': '2026-07-31'])