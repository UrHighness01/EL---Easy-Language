# Demonstrate break and continue
sum = 0
for i in range(1, 10):
    if i == 7:
        break
    if i % 2 == 0:
        continue
    sum = sum + i
print("sum of odd numbers <7:", sum)
