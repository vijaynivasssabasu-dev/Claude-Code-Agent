# Function to find all unique triplets in the array which gives the sum of zero.
def three_sum(nums):
    # Sort the numbers first so we can easily skip duplicates and use two pointers!
    nums.sort()
    result = []
    
    # Loop through each number, treating it as our first fixed number.
    for i in range(len(nums)):
        # If the current number is the same as the previous one, skip it to avoid duplicate triplets!
        if i > 0 and nums[i] == nums[i - 1]:
            continue
            
        # Set our left pointer right after i, and right pointer at the very end.
        left = i + 1
        right = len(nums) - 1
        
        # Move pointers inward to find pairs that add up to -nums[i] (making total sum = 0).
        while left < right:
            current_sum = nums[i] + nums[left] + nums[right]
            
            if current_sum == 0:
                # We found a valid triplet! Add it to our results list.
                result.append([nums[i], nums[left], nums[right]])
                
                # Skip duplicates for the left pointer.
                while left < right and nums[left] == nums[left + 1]:
                    left += 1
                # Skip duplicates for the right pointer.
                while left < right and nums[right] == nums[right - 1]:
                    right -= 1
                    
                # Move both pointers inward to look for new pairs.
                left += 1
                right -= 1
            elif current_sum < 0:
                # Sum is too small, so move the left pointer to a bigger number!
                left += 1
            else:
                # Sum is too big, so move the right pointer to a smaller number!
                right -= 1
                
    return result

# Let's test our baby-friendly 3Sum code!
if __name__ == "__main__":
    # Always add a comment above every function. (Per project rule)
    def main():
        numbers = [-1, 0, 1, 2, -1, -4]
        print("Input numbers:", numbers)
        print("Triplets that sum to zero:", three_sum(numbers))
        
    main()
