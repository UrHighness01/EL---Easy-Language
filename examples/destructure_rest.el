# Rest star pattern in tuple destructuring
vals = (1,2,3,4,5)
(a,*mid,b) = vals
print(a, mid, b)
(*all,) = vals
print(all)
