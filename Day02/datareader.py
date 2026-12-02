import pandas_datareader as pdr
import matplotlib.pyplot as plt
from pandas_datareader import wb

df = pdr.get_data_fred('GS10')
plt.plot(df)
#plt.show()

all_indicator = pdr.wb.get_indicators()
print(all_indicator.iloc[:5,:2])

indicator = pdr.wb.search("life expectancy")
print(indicator.iloc[:5,:2])

all_countries = pdr.wb.get_countries()
print(all_countries.loc[0:5,['name','capitalCity','iso2c']])