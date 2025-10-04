# Dict and list comprehensions
xs = [1,2,3,4,5]
squares = [x*x for x in xs]
evens = {x: x for x in xs if x % 2 == 0}
print(squares)
print(evens)
