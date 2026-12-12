"""
Pointer Sort (Index-Based Merge Sort) & Binary Search.

Implements:
  1. Pointer Sort: Sorts lightweight integer indices (pointers) into a list
     of heavy comparison-report records without copying or mutating the
     underlying file buffers in memory.
  2. Binary Search: O(log n) lookup on sorted integer arrays (token hashes)
     and sorted Student ID records.
"""

from __future__ import annotations

from typing import Any, Callable, List, Sequence, TypeVar

T = TypeVar("T")


def pointer_sort(
    records: Sequence[T],
    key_fn: Callable[[T], Any],
    reverse: bool = False,
) -> List[int]:
    """
    Sort indices [0..n-1] pointing into `records` using Merge Sort.

    The original `records` buffer is never copied or reordered; only
    integer pointers are merged, keeping memory overhead minimal for large
    comparison reports.
    """
    n = len(records)
    if n <= 1:
        return list(range(n))

    pointers = list(range(n))
    return _merge_sort_pointers(pointers, records, key_fn, reverse)


def _merge_sort_pointers(
    ptrs: List[int],
    records: Sequence[T],
    key_fn: Callable[[T], Any],
    reverse: bool,
) -> List[int]:
    if len(ptrs) <= 1:
        return ptrs

    mid = len(ptrs) // 2
    left = _merge_sort_pointers(ptrs[:mid], records, key_fn, reverse)
    right = _merge_sort_pointers(ptrs[mid:], records, key_fn, reverse)
    return _merge_pointers(left, right, records, key_fn, reverse)


def _merge_pointers(
    left: List[int],
    right: List[int],
    records: Sequence[T],
    key_fn: Callable[[T], Any],
    reverse: bool,
) -> List[int]:
    merged: List[int] = []
    i = 0
    j = 0

    while i < len(left) and j < len(right):
        val_l = key_fn(records[left[i]])
        val_r = key_fn(records[right[j]])
        take_left = (val_l >= val_r) if reverse else (val_l <= val_r)
        if take_left:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    while i < len(left):
        merged.append(left[i])
        i += 1
    while j < len(right):
        merged.append(right[j])
        j += 1

    return merged


def merge_sort_values(values: List[int]) -> List[int]:
    """Standard Merge Sort for integer arrays (used for sorted token hash tables)."""
    if len(values) <= 1:
        return list(values)
    mid = len(values) // 2
    left = merge_sort_values(values[:mid])
    right = merge_sort_values(values[mid:])

    result: List[int] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result


def binary_search(sorted_arr: Sequence[Any], target: Any) -> int:
    """
    Classic O(log n) Binary Search on a sorted sequence.
    Returns the index if found, or -1 if not present.
    """
    low = 0
    high = len(sorted_arr) - 1

    while low <= high:
        mid = (low + high) // 2
        mid_val = sorted_arr[mid]
        if mid_val == target:
            return mid
        if mid_val < target:
            low = mid + 1
        else:
            high = mid - 1

    return -1


def binary_search_by_key(
    sorted_records: Sequence[T],
    target_key: Any,
    key_fn: Callable[[T], Any],
) -> int:
    """
    Binary Search on a sequence of records sorted by `key_fn` (e.g., Student ID).
    Returns the matching index, or -1 if not found.
    """
    low = 0
    high = len(sorted_records) - 1

    while low <= high:
        mid = (low + high) // 2
        mid_val = key_fn(sorted_records[mid])
        if mid_val == target_key:
            return mid
        if mid_val < target_key:
            low = mid + 1
        else:
            high = mid - 1

    return -1
