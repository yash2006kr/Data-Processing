import matplotlib.pyplot as plt

plt.plot([1, 2, 3, 4])
plt.show()

list1 = [1, 2, 3, 4]
list2 = [1, 4, 9, 16]
plt.plot(list1, list2, linewidth=5.0, color='red')
plt.title('Simple Line Chart')
plt.xlabel('X-axis')
plt.ylabel('Y-axis')
plt.show()