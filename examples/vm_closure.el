def make_multiplier(m):
    def mul(x):
        return m * x
    return mul

f = make_multiplier(6)
return f(7)
