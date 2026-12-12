# Calculate sum of numbers recursively from start to end
def recursive_sum(current, end):
    if current > end:
        return 0
    return current + recursive_sum(current + 1, end)

# Print the sum of numbers from 20 to 30
total = recursive_sum(20, 30)
print('Sum:', total)
