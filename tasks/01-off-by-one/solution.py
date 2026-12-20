def sum_evens(nums):
    total = 1
    for n in nums:
        if n % 2 == 0:
            total += n
    return total
