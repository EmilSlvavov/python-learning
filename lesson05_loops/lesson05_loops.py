# Lesson 5: Loops
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
# Section 7 asks for input when you run the file (type "quit" to continue).

import random


# ============================================================
# 1. The for loop
# ============================================================

# for goes through each item of a list (Lesson 4), a string, or any other collection.

fruits = ["apple", "banana", "cherry"]

for fruit in fruits:
    print(f"I like {fruit}")
# I like apple
# I like banana
# I like cherry

for ch in "Hi!":         # a string: one character at a time
    print(ch)            # H, i, !

# The same colon + indentation rule as if (Lesson 3).
#
# Java comparison: the enhanced for loop, for (String fruit : fruits).
# Python has no for (int i = 0; i < n; i++) form. You use range() instead.


# ============================================================
# 2. range(): counting
# ============================================================

for i in range(5):           # 0, 1, 2, 3, 4      the 5 is NOT included
    print(i)

for i in range(1, 6):        # 1 to 5
    print(i)

for i in range(0, 20, 5):    # 0, 5, 10, 15       a step of 5
    print(i)

for i in range(10, 0, -1):   # 10 down to 1
    print(i)


# ============================================================
# 3. enumerate(): index and item together
# ============================================================

for i, fruit in enumerate(fruits):
    print(f"{i}: {fruit}")
# 0: apple
# 1: banana
# 2: cherry

for i, fruit in enumerate(fruits, start=1):    # start counting from 1
    print(f"{i}. {fruit}")
# 1. apple
# 2. banana
# 3. cherry

# "i, fruit" is tuple unpacking (Lesson 4): enumerate gives an (index, item) pair each time.
# Avoid for i in range(len(fruits)): it works, but it isn't considered good Python.


# ============================================================
# 4. Building results in a loop (the "accumulator" pattern)
# ============================================================

numbers = [4, 8, 15, 16, 23, 42]

total = 0
for n in numbers:
    total += n          # same as total = total + n
print(total)            # 108

evens: list[int] = []   # ": list[int]" = "a list of ints". Optional notes like this come in Lesson 7.
for n in numbers:
    if n % 2 == 0:      # % is the remainder (Lesson 1): 0 means the number is even
        evens.append(n)
print(evens)            # [4, 8, 16, 42]

# Java comparison: +=, -= and *= work the same, but Python has NO ++ or --. Use i += 1.


# ============================================================
# 5. The while loop
# ============================================================

# while repeats as long as its condition is true.

count = 3
while count > 0:
    print(count)
    count -= 1
print("Liftoff!")       # 3, 2, 1, Liftoff!

# Use for when you know what you're looping over.
# Use while when you loop UNTIL SOMETHING HAPPENS, such as the user typing "quit".
#
# ❗ If the condition never becomes false, you get an infinite loop.
#    Press Ctrl+C in the terminal to stop it.


# ============================================================
# 6. break and continue
# ============================================================

for n in range(1, 10):
    if n == 5:
        break          # exit the loop entirely
    print(n)           # 1 2 3 4

for n in range(1, 6):
    if n == 3:
        continue       # skip the rest of this round, go to the next one
    print(n)           # 1 2 4 5


# ============================================================
# 7. The input loop pattern
# ============================================================

# while True runs forever, and break is the only way out.
# This is how your chatbot works in Lesson 19. You'll see this pattern constantly.

while True:
    text = input("You: ").strip()
    if text.lower() == "quit":
        print("Bye!")
        break
    if not text:              # empty text is falsy (Lesson 3)
        continue
    print(f"You said: {text}")


# ============================================================
# 8. Looping with tuples (unpacking)
# ============================================================

people = [("Alex", 25), ("Sam", 31), ("Jo", 19)]

for name, age in people:
    print(f"{name} is {age}")


# ============================================================
# 9. Nested loops
# ============================================================

for row in range(1, 4):
    for col in range(1, 4):
        print(row * col, end="\t")    # end="\t": finish with a tab instead of a new line
    print()                           # a new line after each row
# 1   2   3
# 2   4   6
# 3   6   9


# ============================================================
# 10. List comprehensions
# ============================================================

# A short way to build a list with a loop.

# The long way:
squares: list[int] = []
for n in range(1, 6):
    squares.append(n * n)

# The same thing as a list comprehension:
squares = [n * n for n in range(1, 6)]
print(squares)                                   # [1, 4, 9, 16, 25]

# Read it as: "n * n FOR each n IN range(1, 6)".

# With a filter at the end:
evens = [n for n in range(10) if n % 2 == 0]
print(evens)                                     # [0, 2, 4, 6, 8]

# Convert every item (split is from Lesson 2):
text = "85,92,78"
scores = [int(s) for s in text.split(",")]
print(scores)                                    # [85, 92, 78]

# Very common in AI code: clean the pieces and drop the empty ones.
chunks = ["  first ", "", "second", "   "]
cleaned = [chunk.strip() for chunk in chunks if chunk.strip()]
print(cleaned)                                   # ['first', 'second']

# Java comparison: similar to stream().map(...).filter(...).toList(), but shorter.


# ============================================================
# 11. while ... else
# ============================================================

# The else of a loop runs only if the loop ended WITHOUT break. Java has nothing like it.
# You won't need it often, but it fits "the player ran out of attempts" exactly.

# random is part of Python. random.randint(1, 100) gives a random whole number from 1 to 100.

secret = random.randint(1, 100)
attempts = 0
max_attempts = 3

while attempts < max_attempts:
    guess = random.randint(1, 100)     # the computer guesses, so the file doesn't have to ask you
    attempts += 1                      # count the attempt BEFORE checking it
    if guess == secret:
        print(f"Correct! You got it in {attempts} attempts!")
        break
else:
    print(f"Game over! The number was {secret}.")
