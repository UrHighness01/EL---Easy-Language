# Sorting Algorithms
# Various sorting algorithms with different time/space complexity characteristics

def quicksort(arr):
    if len(arr) <= 1:
        return arr

    pivot = arr[int(len(arr) / 2)]
    left = []
    middle = []
    right = []

    i = 0
    while i < len(arr):
        if arr[i] < pivot:
            left = left + [arr[i]]
        elif arr[i] > pivot:
            right = right + [arr[i]]
        else:
            middle = middle + [arr[i]]
        i = i + 1

    return quicksort(left) + middle + quicksort(right)

def mergesort(arr):
    if len(arr) <= 1:
        return arr

    mid = int(len(arr) / 2)
    left = []
    right = []

    i = 0
    while i < mid:
        left = left + [arr[i]]
        i = i + 1

    while i < len(arr):
        right = right + [arr[i]]
        i = i + 1

    left = mergesort(left)
    right = mergesort(right)

    return _merge(left, right)

def _merge(left, right):
    result = []
    i = 0
    j = 0

    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            result = result + [left[i]]
            i = i + 1
        else:
            result = result + [right[j]]
            j = j + 1

    while i < len(left):
        result = result + [left[i]]
        i = i + 1

    while j < len(right):
        result = result + [right[j]]
        j = j + 1

    return result

def heapsort(arr):
    n = len(arr)

    i = int(n / 2) - 1
    while i >= 0:
        arr = _heapify(arr, n, i)
        i = i - 1

    i = n - 1
    while i > 0:
        temp = arr[0]
        arr[0] = arr[i]
        arr[i] = temp

        arr = _heapify(arr, i, 0)
        i = i - 1

    return arr

def _heapify(arr, n, i):
    largest = i
    left = 2 * i + 1
    right = 2 * i + 2

    if left < n and arr[left] > arr[largest]:
        largest = left

    if right < n and arr[right] > arr[largest]:
        largest = right

    if largest != i:
        temp = arr[i]
        arr[i] = arr[largest]
        arr[largest] = temp

        arr = _heapify(arr, n, largest)

    return arr

def insertion_sort(arr):
    if len(arr) <= 1:
        return arr

    i = 1
    while i < len(arr):
        key = arr[i]
        j = i - 1

        while j >= 0 and arr[j] > key:
            arr[j + 1] = arr[j]
            j = j - 1

        arr[j + 1] = key
        i = i + 1

    return arr

def selection_sort(arr):
    if len(arr) <= 1:
        return arr

    i = 0
    while i < len(arr) - 1:
        min_idx = i
        j = i + 1

        while j < len(arr):
            if arr[j] < arr[min_idx]:
                min_idx = j
            j = j + 1

        temp = arr[i]
        arr[i] = arr[min_idx]
        arr[min_idx] = temp
        i = i + 1

    return arr

def bubble_sort(arr):
    if len(arr) <= 1:
        return arr

    n = len(arr)
    i = 0
    while i < n - 1:
        j = 0
        swapped = false

        while j < n - i - 1:
            if arr[j] > arr[j + 1]:
                temp = arr[j]
                arr[j] = arr[j + 1]
                arr[j + 1] = temp
                swapped = true
            j = j + 1

        if not swapped:
            break
        i = i + 1

    return arr

def is_sorted(arr, reverse=false):
    if len(arr) <= 1:
        return true

    i = 0
    if reverse:
        while i < len(arr) - 1:
            if arr[i] < arr[i + 1]:
                return false
            i = i + 1
    else:
        while i < len(arr) - 1:
            if arr[i] > arr[i + 1]:
                return false
            i = i + 1

    return true

def timsort(arr):
    min_run = 32
    n = len(arr)

    i = 0
    while i < n:
        end = i + min_run
        if end > n:
            end = n

        run = []
        j = i
        while j < end:
            run = run + [arr[j]]
            j = j + 1

        run = insertion_sort(run)

        j = 0
        while j < len(run):
            arr[i + j] = run[j]
            j = j + 1

        i = i + min_run

    size = min_run
    while size < n:
        i = 0
        while i < n:
            mid = i + size
            end = i + size * 2
            if mid > n:
                mid = n
            if end > n:
                end = n

            if mid < n:
                left = []
                j = i
                while j < mid:
                    left = left + [arr[j]]
                    j = j + 1

                right = []
                while j < end:
                    right = right + [arr[j]]
                    j = j + 1

                merged = _merge(left, right)
                j = 0
                while j < len(merged):
                    arr[i + j] = merged[j]
                    j = j + 1

            i = i + size * 2

        size = size * 2

    return arr

def counting_sort(arr, max_val=null):
    if len(arr) == 0:
        return arr

    if max_val == null:
        max_val = arr[0]
        i = 1
        while i < len(arr):
            if arr[i] > max_val:
                max_val = arr[i]
            i = i + 1

    min_val = arr[0]
    i = 1
    while i < len(arr):
        if arr[i] < min_val:
            min_val = arr[i]
        i = i + 1

    range_size = max_val - min_val + 1
    count = []
    i = 0
    while i < range_size:
        count = count + [0]
        i = i + 1

    i = 0
    while i < len(arr):
        count[arr[i] - min_val] = count[arr[i] - min_val] + 1
        i = i + 1

    result = []
    i = 0
    while i < range_size:
        j = 0
        while j < count[i]:
            result = result + [i + min_val]
            j = j + 1
        i = i + 1

    return result

def radix_sort(arr):
    if len(arr) == 0:
        return arr

    min_val = arr[0]
    i = 1
    while i < len(arr):
        if arr[i] < min_val:
            min_val = arr[i]
        i = i + 1

    shifted = []
    i = 0
    while i < len(arr):
        shifted = shifted + [arr[i] - min_val]
        i = i + 1

    max_val = shifted[0]
    i = 1
    while i < len(shifted):
        if shifted[i] > max_val:
            max_val = shifted[i]
        i = i + 1

    exp = 1
    while max_val / exp > 0:
        shifted = _counting_sort_by_digit(shifted, exp)
        exp = exp * 10

    result = []
    i = 0
    while i < len(shifted):
        result = result + [shifted[i] + min_val]
        i = i + 1

    return result

def _counting_sort_by_digit(arr, exp):
    n = len(arr)
    output = []
    i = 0
    while i < n:
        output = output + [0]
        i = i + 1

    count = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]

    i = 0
    while i < n:
        digit = int((arr[i] / exp) % 10)
        count[digit] = count[digit] + 1
        i = i + 1

    i = 1
    while i < 10:
        count[i] = count[i] + count[i - 1]
        i = i + 1

    i = n - 1
    while i >= 0:
        digit = int((arr[i] / exp) % 10)
        output[count[digit] - 1] = arr[i]
        count[digit] = count[digit] - 1
        i = i - 1

    return output
