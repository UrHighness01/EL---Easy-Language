# Statistics Module
# Statistical functions for data analysis

import math

def mean(data):
    if len(data) == 0:
        return null

    total = 0
    all_int = true
    i = 0
    while i < len(data):
        total = total + data[i]
        if type(data[i]) != "int":
            all_int = false
        i = i + 1

    # Real Python's statistics.mean() computes the sum exactly (via
    # Fraction) and only converts to float at the very end, so an
    # all-int input whose sum divides the count evenly comes back as a
    # plain int (e.g. mean([1,2,2,3,4,7,9]) == 4, not 4.0) - plain `/`
    # division here would always produce a float instead.
    if all_int and total % len(data) == 0:
        return total // len(data)
    return total / len(data)

def median(data):
    if len(data) == 0:
        return null

    sorted_data = sorted(data)
    n = len(sorted_data)
    mid = int(n / 2)

    if n % 2 == 0:
        return (sorted_data[mid - 1] + sorted_data[mid]) / 2
    else:
        return sorted_data[mid]

def mode(data):
    if len(data) == 0:
        # Real Python's statistics.mode() raises StatisticsError (a
        # ValueError subclass) rather than returning a sentinel - an
        # empty mode is meaningless, unlike mean()/median()'s existing
        # null-for-empty convention elsewhere in this module.
        raise ValueError("no mode for empty data")

    counts = {}
    i = 0
    while i < len(data):
        elem = str(data[i])
        if elem in keys(counts):
            counts[elem] = counts[elem] + 1
        else:
            counts[elem] = 1
        i = i + 1

    max_count = 0
    mode_val = null
    for key in keys(counts):
        if counts[key] > max_count:
            max_count = counts[key]
            mode_val = key

    i = 0
    while i < len(data):
        if str(data[i]) == mode_val:
            return data[i]
        i = i + 1

    return null

def variance(data, sample=true):
    if len(data) == 0:
        return null

    m = mean(data)
    if m == null:
        return null

    sum_sq_diff = 0
    i = 0
    while i < len(data):
        diff = data[i] - m
        sum_sq_diff = sum_sq_diff + (diff * diff)
        i = i + 1

    if sample:
        if len(data) <= 1:
            # Real Python's statistics.variance() raises StatisticsError
            # ("variance requires at least two data points") for sample
            # variance on a single point, rather than silently returning
            # a sentinel - dividing by (n - 1) = 0 is genuinely undefined.
            raise ValueError("variance requires at least two data points")
        return sum_sq_diff / (len(data) - 1)
    else:
        return sum_sq_diff / len(data)

def stdev(data, sample=true):
    var = variance(data, sample)
    if var == null:
        return null

    # Real Python's statistics.stdev()/pstdev() take math.sqrt() of the
    # variance - sqrt_newton()'s fixed 0.000001 convergence tolerance
    # loses precision in the last several decimal digits compared to
    # math.sqrt's full double precision (e.g. stdev([1,2,3,4,5]) came
    # out as 1.5811388300841935 instead of CPython's 1.5811388300841898).
    return math.sqrt(var)

def sqrt_newton(x):
    if x < 0:
        return null
    if x == 0:
        return 0

    guess = x / 2
    i = 0
    while i < 20:
        next_guess = (guess + x / guess) / 2
        if abs(next_guess - guess) < 0.000001:
            return next_guess
        guess = next_guess
        i = i + 1

    return guess

def quantile(data, q):
    if len(data) == 0 or q < 0 or q > 1:
        return null

    sorted_data = sorted(data)
    n = len(sorted_data)

    if q == 0:
        return sorted_data[0]
    if q == 1:
        return sorted_data[n - 1]

    pos = q * (n - 1)
    lower_idx = int(pos)
    upper_idx = lower_idx + 1

    if upper_idx >= n:
        return sorted_data[n - 1]

    fraction = pos - lower_idx
    return sorted_data[lower_idx] + fraction * (sorted_data[upper_idx] - sorted_data[lower_idx])

def correlation(x, y):
    if len(x) != len(y) or len(x) == 0:
        return null

    n = len(x)
    mean_x = mean(x)
    mean_y = mean(y)

    if mean_x == null or mean_y == null:
        return null

    sum_xy = 0
    sum_xx = 0
    sum_yy = 0

    i = 0
    while i < n:
        dx = x[i] - mean_x
        dy = y[i] - mean_y
        sum_xy = sum_xy + (dx * dy)
        sum_xx = sum_xx + (dx * dx)
        sum_yy = sum_yy + (dy * dy)
        i = i + 1

    denom = sqrt_newton(sum_xx * sum_yy)
    if denom == null or denom == 0:
        return null

    return sum_xy / denom

def covariance(x, y, sample=true):
    if len(x) != len(y) or len(x) == 0:
        return null

    n = len(x)
    mean_x = mean(x)
    mean_y = mean(y)

    if mean_x == null or mean_y == null:
        return null

    sum_prod = 0
    i = 0
    while i < n:
        sum_prod = sum_prod + ((x[i] - mean_x) * (y[i] - mean_y))
        i = i + 1

    if sample:
        if n <= 1:
            return null
        return sum_prod / (n - 1)
    else:
        return sum_prod / n

class LinearRegression:
    # Mirrors real Python's statistics.LinearRegression namedtuple
    # (slope, intercept): attribute access (.slope/.intercept),
    # subscripting (lr[0] / lr["slope"]), and iteration/unpacking
    # (`slope, intercept = linear_regression(x, y)`) all work. A plain
    # dict return value broke unpacking - iterating a dict yields its
    # keys, so `slope, intercept = ...` bound the strings "slope" and
    # "intercept" instead of the numeric values.
    def __init__(slope, intercept):
        self.slope = slope
        self.intercept = intercept

    def __iter__():
        yield self.slope
        yield self.intercept

    def __getitem__(i):
        if i == 0 or i == "slope":
            return self.slope
        if i == 1 or i == "intercept":
            return self.intercept
        raise IndexError(i)

    def __len__():
        return 2

    def __eq__(other):
        if isinstance(other, LinearRegression):
            return self.slope == other.slope and self.intercept == other.intercept
        if isinstance(other, (tuple, list)) and len(other) == 2:
            return self.slope == other[0] and self.intercept == other[1]
        if isinstance(other, dict):
            return other.get("slope") == self.slope and other.get("intercept") == self.intercept
        return NotImplemented

    def __hash__():
        # Mirrors real Python's statistics.LinearRegression, a NamedTuple:
        # hashable, with hash matching the plain (slope, intercept) tuple so
        # it's usable as a dict key / set member like any other namedtuple.
        return hash((self.slope, self.intercept))

    def __repr__():
        return "LinearRegression(slope=" + repr(self.slope) + ", intercept=" + repr(self.intercept) + ")"


def linear_regression(x, y):
    if len(x) != len(y) or len(x) < 2:
        return null

    n = len(x)
    mean_x = mean(x)
    mean_y = mean(y)

    if mean_x == null or mean_y == null:
        return null

    sum_xy = 0
    sum_xx = 0

    i = 0
    while i < n:
        dx = x[i] - mean_x
        dy = y[i] - mean_y
        sum_xy = sum_xy + (dx * dy)
        sum_xx = sum_xx + (dx * dx)
        i = i + 1

    if sum_xx == 0:
        return null

    slope = sum_xy / sum_xx
    intercept = mean_y - (slope * mean_x)

    return LinearRegression(slope, intercept)

def min_value(data):
    if len(data) == 0:
        return null

    min_val = data[0]
    i = 1
    while i < len(data):
        if data[i] < min_val:
            min_val = data[i]
        i = i + 1

    return min_val

def max_value(data):
    if len(data) == 0:
        return null

    max_val = data[0]
    i = 1
    while i < len(data):
        if data[i] > max_val:
            max_val = data[i]
        i = i + 1

    return max_val

def range_value(data):
    if len(data) == 0:
        return null

    min_val = min_value(data)
    max_val = max_value(data)

    if min_val == null or max_val == null:
        return null

    return max_val - min_val

def sum_values(data):
    total = 0
    i = 0
    while i < len(data):
        total = total + data[i]
        i = i + 1

    return total

def product_values(data):
    if len(data) == 0:
        return 1

    result = 1
    i = 0
    while i < len(data):
        result = result * data[i]
        i = i + 1

    return result

def harmonic_mean(data):
    if len(data) == 0:
        return null

    sum_reciprocals = 0
    i = 0
    while i < len(data):
        if data[i] == 0:
            return null
        sum_reciprocals = sum_reciprocals + (1 / data[i])
        i = i + 1

    return len(data) / sum_reciprocals

def geometric_mean(data):
    if len(data) == 0:
        return null

    prod = product_values(data)
    if prod <= 0:
        return null

    n = len(data)
    return nth_root(prod, n)

def nth_root(x, n):
    if x <= 0 or n <= 0:
        return null

    guess = x / n
    i = 0
    while i < 50:
        next_guess = ((n - 1) * guess + x / pow(guess, n - 1)) / n
        if abs(next_guess - guess) < 0.000001:
            return next_guess
        guess = next_guess
        i = i + 1

    return guess

def pow(base, exp):
    if exp == 0:
        return 1

    result = 1
    i = 0
    while i < exp:
        result = result * base
        i = i + 1

    return result

# ---- Python-parity helpers ----

def pvariance(data):
    # Population variance (divisor n), matching statistics.pvariance.
    return variance(data, false)

def pstdev(data):
    # Population standard deviation, matching statistics.pstdev.
    return stdev(data, false)

def fmean(data):
    # Unlike mean() (which keeps an exact int result for all-int data
    # whose sum divides evenly, e.g. mean([1,2,3]) == 2, not 2.0),
    # fmean() always returns a float - delegating to mean() silently
    # lost that conversion.
    if len(data) == 0:
        return null
    return float(mean(data))

def median_low(data):
    # Low median: for even lengths, the lower of the two middle values.
    if len(data) == 0:
        return null
    sorted_data = sorted(data)
    n = len(sorted_data)
    return sorted_data[(n - 1) // 2]

def median_high(data):
    # High median: for even lengths, the higher of the two middle values.
    if len(data) == 0:
        return null
    sorted_data = sorted(data)
    n = len(sorted_data)
    return sorted_data[n // 2]

def multimode(data):
    # List of all most-common values, in order of first appearance.
    if len(data) == 0:
        return []
    counts = {}
    order = []
    i = 0
    while i < len(data):
        key = str(data[i])
        if key in counts:
            counts[key] = counts[key] + 1
        else:
            counts[key] = 1
            order = append(order, data[i])
        i = i + 1
    max_count = 0
    for k in keys(counts):
        if counts[k] > max_count:
            max_count = counts[k]
    result = []
    i = 0
    while i < len(order):
        if counts[str(order[i])] == max_count:
            result = append(result, order[i])
        i = i + 1
    return result

def quantiles(data, n=4, method="exclusive"):
    # Cut points dividing data into n intervals with equal probability -
    # mirrors CPython's statistics.quantiles for both methods.
    m = len(data)
    if n < 1 or m < 2:
        return null
    sorted_data = sorted(data)
    result = []
    i = 1
    while i < n:
        if method == "inclusive":
            span = m - 1
            j = (i * span) // n
            delta = i * span - j * n
            value = (sorted_data[j] * (n - delta) + sorted_data[j + 1] * delta) / n
        else:
            span = m + 1
            j = (i * span) // n
            delta = i * span - j * n
            value = (sorted_data[j - 1] * (n - delta) + sorted_data[j] * delta) / n
        result = append(result, value)
        i = i + 1
    return result

class NormalDist:
    def __init__(mu=0.0, sigma=1.0):
        self.mu = mu
        self.sigma = sigma

    @property
    def mean():
        return self.mu

    @property
    def stdev():
        return self.sigma

    @property
    def variance():
        return self.sigma * self.sigma

    def pdf(x):
        if self.sigma <= 0:
            raise ValueError("pdf() not defined when sigma is zero")
        diff = x - self.mu
        exponent = -(diff * diff) / (2 * self.sigma * self.sigma)
        return math.exp(exponent) / (self.sigma * math.sqrt(2 * math.pi))

    def cdf(x):
        if self.sigma <= 0:
            raise ValueError("cdf() not defined when sigma is zero")
        z = (x - self.mu) / (self.sigma * math.sqrt(2))
        return 0.5 * (1.0 + math.erf(z))

    def __add__(other):
        if isinstance(other, NormalDist):
            return NormalDist(self.mu + other.mu, math.sqrt(self.sigma * self.sigma + other.sigma * other.sigma))
        return NormalDist(self.mu + other, self.sigma)

    def __sub__(other):
        if isinstance(other, NormalDist):
            return NormalDist(self.mu - other.mu, math.sqrt(self.sigma * self.sigma + other.sigma * other.sigma))
        return NormalDist(self.mu - other, self.sigma)

    def __mul__(other):
        return NormalDist(self.mu * other, abs(self.sigma * other))

    def __repr__():
        return "NormalDist(mu=" + repr(self.mu) + ", sigma=" + repr(self.sigma) + ")"

def _normaldist_from_samples(data):
    m = mean(data)
    s = stdev(data)
    return NormalDist(m, s)

NormalDist.from_samples = staticmethod(_normaldist_from_samples)

__all__ = ['mean', 'median', 'mode', 'variance', 'stdev', 'quantile', 'correlation',
           'covariance', 'linear_regression', 'min_value', 'max_value', 'range_value',
           'sum_values', 'product_values', 'harmonic_mean', 'geometric_mean', 'pow',
           'pvariance', 'pstdev', 'fmean', 'median_low', 'median_high', 'multimode',
           'quantiles', 'NormalDist', 'LinearRegression']
