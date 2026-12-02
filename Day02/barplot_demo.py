import matplotlib.pyplot as plt

days_in_year = [88,225,365,687,4333,10756]
plt.bar(range(len(days_in_year)), days_in_year)
plt.title('Days in Each Planet\'s Year')
plt.xlabel('Planet')
plt.ylabel('Days')
plt.show()