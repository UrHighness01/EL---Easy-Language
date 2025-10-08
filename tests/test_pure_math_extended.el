# Test extended pure math module functions

import math

# Test trigonometric functions
print("Testing trigonometric functions...")
assert math.sin(0.0) < 0.001, "sin(0) should be ~0"
assert math.cos(0.0) > 0.999, "cos(0) should be ~1"
assert math.tan(0.0) < 0.001, "tan(0) should be ~0"

# Test PI/2
sin_pi_2 = math.sin(math.PI / 2)
assert sin_pi_2 > 0.999 and sin_pi_2 < 1.001, "sin(PI/2) should be ~1"

cos_pi_2 = math.cos(math.PI / 2)
assert cos_pi_2 > -0.001 and cos_pi_2 < 0.001, "cos(PI/2) should be ~0"

# Test inverse trig
asin_0_5 = math.asin(0.5)
assert asin_0_5 > 0.52 and asin_0_5 < 0.53, "asin(0.5) should be ~0.5236"

acos_0_5 = math.acos(0.5)
assert acos_0_5 > 1.04 and acos_0_5 < 1.05, "acos(0.5) should be ~1.047"

atan_1 = math.atan(1.0)
assert atan_1 > 0.78 and atan_1 < 0.79, "atan(1) should be ~PI/4"

# Test atan2
atan2_val = math.atan2(1.0, 1.0)
assert atan2_val > 0.78 and atan2_val < 0.79, "atan2(1,1) should be ~PI/4"

# Test angle conversion
deg = math.degrees(math.PI)
assert deg > 179.9 and deg < 180.1, "PI radians should be ~180 degrees"

rad = math.radians(180.0)
assert rad > 3.14 and rad < 3.15, "180 degrees should be ~PI radians"

print("Trigonometric functions OK")

# Test exponential and logarithmic functions
print("Testing exponential and logarithmic functions...")

exp_0 = math.exp(0.0)
assert exp_0 > 0.999 and exp_0 < 1.001, "exp(0) should be ~1"

exp_1 = math.exp(1.0)
assert exp_1 > 2.71 and exp_1 < 2.72, "exp(1) should be ~e"

log_e = math.log(math.E)
assert log_e > 0.999 and log_e < 1.001, "log(e) should be ~1"

log_1 = math.log(1.0)
assert log_1 > -0.001 and log_1 < 0.001, "log(1) should be ~0"

log10_100 = math.log10(100.0)
assert log10_100 > 1.999 and log10_100 < 2.001, "log10(100) should be ~2"

log2_8 = math.log2(8.0)
assert log2_8 > 2.999 and log2_8 < 3.001, "log2(8) should be ~3"

sqrt_4 = math.sqrt(4.0)
assert sqrt_4 > 1.999 and sqrt_4 < 2.001, "sqrt(4) should be ~2"

sqrt_2 = math.sqrt(2.0)
assert sqrt_2 > 1.41 and sqrt_2 < 1.42, "sqrt(2) should be ~1.414"

pow_2_3 = math.pow(2.0, 3.0)
assert pow_2_3 > 7.999 and pow_2_3 < 8.001, "pow(2,3) should be ~8"

pow_4_0_5 = math.pow(4.0, 0.5)
assert pow_4_0_5 > 1.999 and pow_4_0_5 < 2.001, "pow(4,0.5) should be ~2"

print("Exponential and logarithmic functions OK")

# Test hyperbolic functions
print("Testing hyperbolic functions...")

sinh_0 = math.sinh(0.0)
assert sinh_0 > -0.001 and sinh_0 < 0.001, "sinh(0) should be ~0"

cosh_0 = math.cosh(0.0)
assert cosh_0 > 0.999 and cosh_0 < 1.001, "cosh(0) should be ~1"

tanh_0 = math.tanh(0.0)
assert tanh_0 > -0.001 and tanh_0 < 0.001, "tanh(0) should be ~0"

sinh_1 = math.sinh(1.0)
assert sinh_1 > 1.17 and sinh_1 < 1.18, "sinh(1) should be ~1.175"

print("Hyperbolic functions OK")

# Test rounding functions
print("Testing rounding functions...")

assert math.ceil(3.2) == 4, "ceil(3.2) should be 4"
assert math.ceil(3.0) == 3, "ceil(3.0) should be 3"
assert math.ceil(-3.2) == -3, "ceil(-3.2) should be -3"

assert math.floor(3.7) == 3, "floor(3.7) should be 3"
assert math.floor(3.0) == 3, "floor(3.0) should be 3"
assert math.floor(-3.7) == -4, "floor(-3.7) should be -4"

assert math.trunc(3.7) == 3, "trunc(3.7) should be 3"
assert math.trunc(-3.7) == -3, "trunc(-3.7) should be -3"

assert math.fabs(-5.5) == 5.5, "fabs(-5.5) should be 5.5"
assert math.fabs(5.5) == 5.5, "fabs(5.5) should be 5.5"

assert math.copysign(3.0, -1.0) == -3.0, "copysign(3, -1) should be -3"
assert math.copysign(-3.0, 1.0) == 3.0, "copysign(-3, 1) should be 3"

fmod_val = math.fmod(7.0, 3.0)
assert fmod_val > 0.999 and fmod_val < 1.001, "fmod(7, 3) should be ~1"

parts = math.modf(3.75)
assert parts[0] > 0.74 and parts[0] < 0.76, "modf(3.75) fractional part should be ~0.75"
assert parts[1] == 3, "modf(3.75) integer part should be 3"

print("Rounding functions OK")

print("\nAll extended math tests passed!")
