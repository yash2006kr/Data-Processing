import pandas as pd
from pathlib import Path

dataset_path = Path(__file__).resolve().with_name("titanic-dataset.csv")
titanic_df = pd.read_csv(dataset_path)
print(titanic_df.info())
print(titanic_df.shape)
print(titanic_df.describe())

#count records excluding missing values
print(titanic_df['Cabin'].value_counts(dropna=True))
#count records including missing values (NaN-Not a Number)
print(titanic_df['Cabin'].value_counts(dropna=False))
#returns True for Nan values, else False
print(titanic_df['Cabin'].isnull())
#returns False for Nan values, else True
print(titanic_df['Cabin'].notnull())
#returns total NaN values in the column
print(titanic_df['Cabin'].isnull().sum())
#returns total NaN values in the dataframe
print(titanic_df.isnull().sum().sum())

#deleting columns with at least 500 NaN values
new_df = titanic_df.dropna(axis=1, thresh=500)
print(new_df.info())
#deleting rows where age is NaN
age_df = titanic_df.dropna(axis=0, subset=['Age'])
print(age_df.info())

#Replacing missing values
avg_age = titanic_df['Age'].mean(axis=0)
print(f"Average age: {avg_age}")
median_age = titanic_df['Age'].median(axis=0)
print(f"Median age: {median_age}")
titanic_df['Age'] = titanic_df['Age'].fillna(avg_age, inplace=True)
print(titanic_df.isnull().sum())

#replacing missing values with value in maximum records
town_count = titanic_df['Embarked'].value_counts(dropna=True)
print(f"Town count: {town_count}")
most = town_count.idxmax()
print(f"Most used Town: {most}")
titanic_df['Embarked'] = titanic_df['Embarked'].fillna(most)
print(titanic_df.isnull().sum())
