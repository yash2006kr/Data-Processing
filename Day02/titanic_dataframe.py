from pathlib import Path
import pandas as pd

dataset_path = Path(__file__).resolve().with_name("titanic-dataset.csv")
titanic_df = pd.read_csv(dataset_path)
print(titanic_df.shape)
print(titanic_df.columns)
print(titanic_df.info())
print(titanic_df.head())