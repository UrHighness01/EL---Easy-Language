# Test statistics module
import statistics

def test_mean():
    data = [1, 2, 3, 4, 5]
    result = statistics.mean(data)
    assert result == 3, "Mean of [1,2,3,4,5] should be 3"

    assert statistics.mean([]) == null, "Mean of empty list should be null"
    assert statistics.mean([10]) == 10, "Mean of [10] should be 10"
    print("✓ test_mean")

def test_median():
    assert statistics.median([1, 2, 3, 4, 5]) == 3, "Median of odd list"
    assert statistics.median([1, 2, 3, 4]) == 2.5, "Median of even list"
    assert statistics.median([5]) == 5, "Median of single element"
    assert statistics.median([]) == null, "Median of empty list"
    print("✓ test_median")

def test_mode():
    assert statistics.mode([1, 2, 2, 3, 3, 3]) == 3, "Mode should be 3"
    assert statistics.mode([1, 1, 2, 2]) == 1, "Mode should be first with max count"
    assert statistics.mode([5]) == 5, "Mode of single element"
    assert statistics.mode([]) == null, "Mode of empty list"
    print("✓ test_mode")

def test_variance():
    data = [2, 4, 4, 4, 5, 5, 7, 9]
    var_sample = statistics.variance(data, true)
    assert var_sample > 4 and var_sample < 5, "Sample variance should be ~4.57"

    var_pop = statistics.variance(data, false)
    assert var_pop > 3 and var_pop < 5, "Population variance should be ~4"

    assert statistics.variance([]) == null, "Variance of empty list"
    assert statistics.variance([5], true) == null, "Sample variance of single element"
    print("✓ test_variance")

def test_stdev():
    data = [2, 4, 4, 4, 5, 5, 7, 9]
    sd = statistics.stdev(data, true)
    assert sd > 2 and sd < 2.5, "Standard deviation should be ~2.14"

    assert statistics.stdev([]) == null, "Stdev of empty list"
    print("✓ test_stdev")

def test_quantile():
    data = [1, 2, 3, 4, 5]
    assert statistics.quantile(data, 0) == 1, "0th quantile"
    assert statistics.quantile(data, 0.5) == 3, "50th percentile (median)"
    assert statistics.quantile(data, 1) == 5, "100th quantile"

    q25 = statistics.quantile(data, 0.25)
    assert q25 > 1.5 and q25 < 2.5, "25th percentile"

    assert statistics.quantile([], 0.5) == null, "Quantile of empty list"
    print("✓ test_quantile")

def test_correlation():
    x = [1, 2, 3, 4, 5]
    y = [2, 4, 6, 8, 10]
    corr = statistics.correlation(x, y)
    assert corr > 0.99 and corr <= 1, "Perfect positive correlation"

    y_neg = [10, 8, 6, 4, 2]
    corr_neg = statistics.correlation(x, y_neg)
    assert corr_neg < -0.99 and corr_neg >= -1, "Perfect negative correlation"

    assert statistics.correlation([], []) == null, "Correlation of empty lists"
    assert statistics.correlation([1, 2], [3]) == null, "Different lengths"
    print("✓ test_correlation")

def test_covariance():
    x = [1, 2, 3, 4, 5]
    y = [2, 4, 6, 8, 10]
    cov = statistics.covariance(x, y, true)
    assert cov > 4 and cov < 6, "Sample covariance should be 5"

    assert statistics.covariance([], [], true) == null, "Covariance of empty lists"
    print("✓ test_covariance")

def test_linear_regression():
    x = [1, 2, 3, 4, 5]
    y = [2, 4, 6, 8, 10]
    result = statistics.linear_regression(x, y)

    assert result != null, "Regression should return result"
    assert result["slope"] == 2, "Slope should be 2"
    assert result["intercept"] == 0, "Intercept should be 0"

    assert statistics.linear_regression([], []) == null, "Regression of empty lists"
    assert statistics.linear_regression([1], [2]) == null, "Need at least 2 points"

    # LinearRegression mirrors real Python's NamedTuple: hashable, with hash
    # matching the plain (slope, intercept) tuple, so it works as a dict key.
    assert hash(result) == hash((result["slope"], result["intercept"])), "Hash should match (slope, intercept) tuple hash"
    d = {}
    d[result] = "ok"
    assert d[result] == "ok", "LinearRegression should be usable as a dict key"

    result2 = statistics.linear_regression(x, y)
    assert result == result2, "Equal regressions should compare equal"
    assert hash(result) == hash(result2), "Equal regressions should hash equal"

    print("✓ test_linear_regression")

def test_min_max_range():
    data = [3, 1, 4, 1, 5, 9, 2, 6]
    assert statistics.min_value(data) == 1, "Min should be 1"
    assert statistics.max_value(data) == 9, "Max should be 9"
    assert statistics.range_value(data) == 8, "Range should be 8"

    assert statistics.min_value([]) == null, "Min of empty list"
    assert statistics.max_value([]) == null, "Max of empty list"
    assert statistics.range_value([]) == null, "Range of empty list"
    print("✓ test_min_max_range")

def test_sum_product():
    data = [1, 2, 3, 4, 5]
    assert statistics.sum_values(data) == 15, "Sum should be 15"
    assert statistics.product_values(data) == 120, "Product should be 120"

    assert statistics.sum_values([]) == 0, "Sum of empty list is 0"
    assert statistics.product_values([]) == 1, "Product of empty list is 1"
    print("✓ test_sum_product")

def test_harmonic_mean():
    data = [1, 2, 4]
    hm = statistics.harmonic_mean(data)
    assert hm > 1.7 and hm < 1.8, "Harmonic mean should be ~1.714"

    assert statistics.harmonic_mean([]) == null, "Harmonic mean of empty list"
    assert statistics.harmonic_mean([0, 1, 2]) == null, "Harmonic mean with zero"
    print("✓ test_harmonic_mean")

def test_geometric_mean():
    data = [2, 8]
    gm = statistics.geometric_mean(data)
    assert gm > 3.99 and gm < 4.01, "Geometric mean of [2, 8] should be ~4"

    assert statistics.geometric_mean([]) == null, "Geometric mean of empty list"
    print("✓ test_geometric_mean")

# Run all tests
test_mean()
test_median()
test_mode()
test_variance()
test_stdev()
test_quantile()
test_correlation()
test_covariance()
test_linear_regression()
test_min_max_range()
test_sum_product()
test_harmonic_mean()
test_geometric_mean()

print("\n✅ All statistics tests passed!")
