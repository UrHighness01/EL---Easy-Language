# Multi-clause list and dict comprehensions
xs = [1,2,3]
ys = [4,5]
prods = [x*y for x in xs for y in ys if (x*y) % 2 == 0]
print(prods)

pairs = [(x,y) for x in xs if x > 1 for y in ys if y < 5]
print(pairs)

d = {x: y for x in xs for y in ys}
print(d)
