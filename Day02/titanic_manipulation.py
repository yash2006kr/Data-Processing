import pandas as pd
from pathlib import Path

dataset_path = Path(__file__).resolve().with_name("titanic-dataset.csv")
titanic_df = pd.read_csv(dataset_path)
print(titanic_df.info())

titanic_df.drop(['Cabin'], axis=1, inplace=True)
print(titanic_df.info())

titanic_df.drop([0,1,2,3,4], axis=0, inplace=True)
print(titanic_df.info())

print(titanic_df.iloc[1:10])

titanic_df.rename(index={6:'a', 7:'b', 8:'c'}, inplace=True)
print(titanic_df.loc[['a','b','c']])

index_pos = titanic_df.iloc[1:10]
print(index_pos[["PassengerId","Survived","Fare"]])