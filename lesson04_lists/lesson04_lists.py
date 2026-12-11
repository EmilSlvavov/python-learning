# Lesson 4: Lists
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.


# ============================================================
# 1. Creating lists
# ============================================================

# A list is an ordered collection of items in [].

fruits = ["apple", "banana", "cherry"]
numbers = [10, 20, 30, 40]
mixed = ["Alex", 25, True, 1.78]    # different types are allowed
empty = []

print(fruits)          # ['apple', 'banana', 'cherry']
print(len(fruits))     # 3         len() (Lesson 2) counts items, like it counts characters
print(numbers)         # [10, 20, 30, 40]
print(mixed)           # ['Alex', 25, True, 1.78]
print(len(empty))      # 0

# Java comparison: like ArrayList, but built in, no import needed, and no fixed type or size.


# ============================================================
# 2. Indexing and slicing (same as strings)
# ============================================================

# Everything about [start:end:step] from Lesson 2 works here too.

fruits = ["apple", "banana", "cherry", "date"]

print(fruits[0])      # apple
print(fruits[-1])     # date
print(fruits[1:3])    # ['banana', 'cherry']      the end is not included
print(fruits[::-1])   # ['date', 'cherry', 'banana', 'apple']
print(fruits[:99])    # all 4 items: slicing never crashes past the end


# ============================================================
# 3. Lists can be changed (unlike strings)
# ============================================================

fruits = ["apple", "banana", "cherry"]
fruits[1] = "blueberry"
print(fruits)          # ['apple', 'blueberry', 'cherry']

# "hello"[0] = "H"     # ❌ TypeError: strings can't be changed, lists can


# ============================================================
# 4. Adding items
# ============================================================

fruits = ["apple", "banana"]

fruits.append("cherry")          # add to the end
print(fruits)                    # ['apple', 'banana', 'cherry']

fruits.insert(0, "mango")        # insert at a position
print(fruits)                    # ['mango', 'apple', 'banana', 'cherry']

fruits.extend(["kiwi", "lime"])  # add several items
print(fruits)                    # ['mango', 'apple', 'banana', 'cherry', 'kiwi', 'lime']


# ============================================================
# 5. Removing items
# ============================================================

fruits = ["apple", "banana", "cherry", "banana"]

fruits.remove("banana")    # removes the FIRST match by value
print(fruits)              # ['apple', 'cherry', 'banana']

last = fruits.pop()        # removes AND returns the last item
print(last)                # banana

first = fruits.pop(0)      # removes AND returns the item at index 0
print(first)               # apple

del fruits[0]              # delete by index, returns nothing
print(fruits)              # []
fruits.clear()             # empty the whole list

# fruits.remove("grape")   # ❌ ValueError: the item isn't in the list. Check first:
if "grape" in fruits:
    fruits.remove("grape")

# Use pop() only when you really want to REMOVE the item.
# To just read the first three items, use slicing: scores[:3]


# ============================================================
# 6. Searching and counting
# ============================================================

nums = [3, 1, 4, 1, 5, 9]

print(4 in nums)          # True
print(nums.index(5))      # 4      position of the first 5 (crashes if missing)
print(nums.count(1))      # 2


# ============================================================
# 7. Sorting
# ============================================================

nums.sort()                      # sorts THIS list in place
print(nums)                      # [1, 1, 3, 4, 5, 9]

nums.sort(reverse=True)
print(nums)                      # [9, 5, 4, 3, 1, 1]

original = [3, 1, 2]
new = sorted(original)           # returns a NEW sorted list
print(original, new)             # [3, 1, 2] [1, 2, 3]

words = ["banana", "Apple", "cherry"]
words.sort(key=str.lower)        # sort ignoring capitalization
print(words)                     # ['Apple', 'banana', 'cherry']

# ❌ A classic mistake: .sort() returns None.
# nums = nums.sort()             # nums is now None!
nums.sort()                      # this is how to do it


# ============================================================
# 8. Built-in functions for lists
# ============================================================

scores = [85, 92, 78, 95, 88]

print(len(scores))                  # 5
print(sum(scores))                  # 438
print(min(scores))                  # 78
print(max(scores))                  # 95
print(sum(scores) / len(scores))    # 87.6      the average


# ============================================================
# 9. Lists of lists
# ============================================================

grid = [
    [1, 2, 3],
    [4, 5, 6],
]

print(grid[1])       # [4, 5, 6]
print(grid[1][2])    # 6      row 1, then item 2 of that row


# ============================================================
# 10. Copying a list (a common trap)
# ============================================================

a = [1, 2, 3]
b = a            # NOT a copy. Both names point to the SAME list
b.append(4)
print(a)         # [1, 2, 3, 4]      a changed too!

c = a.copy()     # a real copy (or a[:], or list(a))
c.append(5)
print(a)         # [1, 2, 3, 4]      unchanged
print(c)         # [1, 2, 3, 4, 5]

# Java comparison: works like Java object references. b = a copies the reference, not the list.


# ============================================================
# 11. Strings <-> lists (recap of Lesson 2)
# ============================================================

tags = "python,ai,rag".split(",")
print(tags)                          # ['python', 'ai', 'rag']
print(", ".join(tags))               # python, ai, rag


# ============================================================
# 12. Tuples: lists that can't change
# ============================================================

point = (10, 20)
print(point[0])       # 10
# point[0] = 5        # ❌ TypeError: tuples can't be changed

x, y = point          # UNPACKING: one variable per item
print(x, y)           # 10 20

# Use a tuple for fixed groups of values, like coordinates or RGB colors.
# You'll see unpacking everywhere in Python.
