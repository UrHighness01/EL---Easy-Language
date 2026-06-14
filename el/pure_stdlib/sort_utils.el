# Pure EL Sort Utilities Module

def is_sorted(lst):
    i = 1
    while i < len(lst):
        if lst[i - 1] > lst[i]:
            return false
        i = i + 1
    return true

def merge_sorted(a, b):
    result = []
    i = 0
    j = 0
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            result = append(result, a[i])
            i = i + 1
        else:
            result = append(result, b[j])
            j = j + 1
    while i < len(a):
        result = append(result, a[i])
        i = i + 1
    while j < len(b):
        result = append(result, b[j])
        j = j + 1
    return result

def nth_smallest(lst, n):
    sorted_lst = sort(lst)
    idx = int(n)
    if idx >= 0 and idx < len(sorted_lst):
        return sorted_lst[idx]
    return null

def nth_largest(lst, n):
    sorted_lst = sort(lst)
    idx = len(sorted_lst) - 1 - int(n)
    if idx >= 0 and idx < len(sorted_lst):
        return sorted_lst[idx]
    return null

def top_n(lst, n):
    sorted_lst = sort(lst)
    cnt = int(n)
    if cnt > len(sorted_lst):
        cnt = len(sorted_lst)
    result = []
    i = len(sorted_lst) - 1
    while i >= len(sorted_lst) - cnt:
        result = append(result, sorted_lst[i])
        i = i - 1
    return result

def bottom_n(lst, n):
    sorted_lst = sort(lst)
    cnt = int(n)
    if cnt > len(sorted_lst):
        cnt = len(sorted_lst)
    result = []
    i = 0
    while i < cnt:
        result = append(result, sorted_lst[i])
        i = i + 1
    return result

def sort(lst):
    if len(lst) <= 1:
        return lst
    mid = len(lst) // 2
    left = sort(lst[0:mid])
    right = sort(lst[mid:])
    return merge_sorted(left, right)
