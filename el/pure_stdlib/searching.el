# Searching Algorithms
# Various search algorithms for different use cases

def binary_search(arr, target):
    left = 0
    right = len(arr) - 1

    while left <= right:
        mid = int((left + right) / 2)

        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1

    return -1

def linear_search(arr, target):
    i = 0
    while i < len(arr):
        if arr[i] == target:
            return i
        i = i + 1

    return -1

def interpolation_search(arr, target):
    left = 0
    right = len(arr) - 1

    while left <= right and target >= arr[left] and target <= arr[right]:
        if left == right:
            if arr[left] == target:
                return left
            return -1

        if arr[right] == arr[left]:
            if arr[left] == target:
                return left
            return -1

        pos = int(left + ((target - arr[left]) * (right - left)) / (arr[right] - arr[left]))

        if pos < 0 or pos >= len(arr):
            return -1

        if arr[pos] == target:
            return pos
        elif arr[pos] < target:
            left = pos + 1
        else:
            right = pos - 1

    return -1

def exponential_search(arr, target):
    if len(arr) == 0:
        return -1

    if arr[0] == target:
        return 0

    i = 1
    while i < len(arr) and arr[i] <= target:
        i = i * 2

    left = int(i / 2)
    right = i
    if right >= len(arr):
        right = len(arr) - 1

    while left <= right:
        mid = int((left + right) / 2)

        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1

    return -1

def jump_search(arr, target):
    n = len(arr)
    if n == 0:
        return -1

    step = int(sqrt_int(n))
    prev = 0

    while prev < n and arr[min_int(step, n) - 1] < target:
        prev = step
        step = step + int(sqrt_int(n))
        if prev >= n:
            return -1

    while prev < n and arr[prev] < target:
        prev = prev + 1
        if prev == min_int(step, n):
            return -1

    if prev < n and arr[prev] == target:
        return prev

    return -1

def sqrt_int(n):
    if n == 0:
        return 0

    x = n
    y = int((x + 1) / 2)

    while y < x:
        x = y
        y = int((x + int(n / x)) / 2)

    return x

def min_int(a, b):
    if a < b:
        return a
    return b

def ternary_search(arr, target):
    left = 0
    right = len(arr) - 1

    while left <= right:
        mid1 = int(left + (right - left) / 3)
        mid2 = int(right - (right - left) / 3)

        if arr[mid1] == target:
            return mid1
        if arr[mid2] == target:
            return mid2

        if target < arr[mid1]:
            right = mid1 - 1
        elif target > arr[mid2]:
            left = mid2 + 1
        else:
            left = mid1 + 1
            right = mid2 - 1

    return -1

def find_first_occurrence(arr, target):
    result = -1
    left = 0
    right = len(arr) - 1

    while left <= right:
        mid = int((left + right) / 2)

        if arr[mid] == target:
            result = mid
            right = mid - 1
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1

    return result

def find_last_occurrence(arr, target):
    result = -1
    left = 0
    right = len(arr) - 1

    while left <= right:
        mid = int((left + right) / 2)

        if arr[mid] == target:
            result = mid
            left = mid + 1
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1

    return result
