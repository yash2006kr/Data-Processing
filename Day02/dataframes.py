import pandas as pd

# creating dataframe from lists
rollNos = [101, 102, 103, 104, 105]
stud_names = ['Ramesh', 'Suresh', 'Mahesh', 'Naresh', 'Rajesh']
marks = [90, 80, 70, 60, 50]
stud_data1 = {'RollNo': rollNos, 'Name': stud_names, 'Marks': marks}
df1 = pd.DataFrame(stud_data1)
print(df1)

#creating dataframe from pandas series
series1 = pd.Series(rollNos)
series2 = pd.Series(stud_names)
series3 = pd.Series(marks)
stud_data2 = {'RollNo': series1, 'Name': series2, 'Marks': series3}
df2 = pd.DataFrame(stud_data2)
df2.index = ['stud1', 'stud2', 'stud3', 'stud4', 'stud5']
df2.columns = ['RollNo', 'Name', 'Marks']
print(df2)
print(df2.describe())
print(df2.head())
print(df2.head(3))
print(df2.tail())
print(df2.tail(3))
print(df2.head(-3))
print(df2.tail(-3))
print(df2.shape)
print(len(df2))
print(df2.columns)
print(df2.values)