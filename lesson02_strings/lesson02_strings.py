# Lesson 2: Strings in depth
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# Strings are the most important type for your goal: everything you send to
# and receive from OpenAI is text.


# ============================================================
# 1. Creating strings
# ============================================================

a = "double quotes"
b = 'single quotes'          # exactly the same thing in Python
c = "It's easy"              # use double quotes when the text has an apostrophe
d = 'She said "hi"'          # and single quotes when it has double quotes
print(a, b, c, d)

# Java comparison: Python has no separate char type. 'a' is just a string of length 1.


# ============================================================
# 2. Multi-line strings
# ============================================================

# Triple quotes let you write text across several lines. You'll use these for OpenAI prompts.

prompt = """You are a helpful assistant.
Answer briefly.
Always be polite."""

print(prompt)

# They also work as f-strings (Lesson 1: the f replaces {} with a value):

topic = "Python"
prompt2 = f"""Explain {topic} to a beginner.
Use simple words."""

print(prompt2)


# ============================================================
# 3. Escape characters
# ============================================================

print("Line 1\nLine 2")       # \n = new line
print("Name:\tAlex")          # \t = tab
print("A \"quoted\" word")    # \" = a quote inside quotes
print("C:\\Users\\Alex")      # \\ = a single backslash

# Windows path tip: an r before the quotes makes a RAW STRING, so backslashes stay as they are.

path = r"C:\Users\Officiary FMI\Documents"
print(path)                   # C:\Users\Officiary FMI\Documents


# ============================================================
# 4. Length and joining strings
# ============================================================

word = "Python"
print(len(word))              # 6        len() counts the characters

full = "Py" + "thon"          # joining (concatenation)
line = "-" * 20               # repetition
print(full)                   # Python
print(line)                   # --------------------

# print("Age: " + 25)         # ❌ TypeError: you can't add a string and an int
print("Age: " + str(25))      # Age: 25  convert first, or use an f-string


# ============================================================
# 5. Indexing: getting one character
# ============================================================

# Positions start at 0. Negative positions count from the end.
#
#    P   y   t   h   o   n
#    0   1   2   3   4   5
#   -6  -5  -4  -3  -2  -1

print(word[0])     # P
print(word[3])     # h
print(word[-1])    # n   the last character
print(word[-2])    # o
# print(word[6])   # ❌ IndexError: string index out of range


# ============================================================
# 6. Slicing: getting part of a string
# ============================================================

# The syntax is text[start:end]. The END IS NOT INCLUDED.

print(word[0:2])    # Py
print(word[2:])     # thon     from index 2 to the end
print(word[:4])     # Pyth     from the start up to (not including) index 4
print(word[-3:])    # hon      the last 3 characters
print(word[::-1])   # nohtyP   reversed (a step of -1)

# Full form: text[start:end:step]
print("abcdef"[::2])    # ace


# ============================================================
# 7. String methods
# ============================================================

text = "  Hello World  "

print(text.upper())                      # "  HELLO WORLD  "
print(text.lower())                      # "  hello world  "
print(text.strip())                      # "Hello World"         removes spaces at both ends
print(text.replace("World", "Python"))   # "  Hello Python  "

s = "hello world"
print(s.title())             # Hello World
print(s.capitalize())        # Hello world
print(s.count("o"))          # 2
print(s.find("world"))       # 6      (-1 if not found)
print(s.startswith("he"))    # True
print(s.endswith("!"))       # False

# STRINGS CAN'T BE CHANGED. Methods return a NEW string, so you have to save the result:

name = "alex"
print(name.upper())          # ALEX
print(name)                  # alex   name itself did not change
name = name.upper()          # save the result
print(name)                  # ALEX

# Java comparison: the same as Java's String, which can't be changed either.


# ============================================================
# 8. split and join (key for RAG)
# ============================================================

# split breaks a string into a LIST, join glues a list back together.

sentence = "I love learning Python"
words = sentence.split()           # no argument: split on whitespace
print(words)                       # ['I', 'love', 'learning', 'Python']
print(len(words))                  # 4      a word count!

csv = "apple,banana,cherry"
print(csv.split(","))              # ['apple', 'banana', 'cherry']

print(" ".join(words))             # I love learning Python
print("-".join(words))             # I-love-learning-Python

# Java comparison: in Python, join is called on the SEPARATOR: " ".join(words).
# In Java it's String.join(" ", words).
#
# Splitting text into pieces like this is how RAG prepares documents (chunking, Lesson 24).


# ============================================================
# 9. Checking if text contains something
# ============================================================

email = "user@gmail.com"
print("@" in email)          # True
print("yahoo" in email)      # False
print("x" not in email)      # True


# ============================================================
# 10. Format specs in f-strings
# ============================================================

# After a colon inside the {} you can say HOW to show the value.

price = 3.14159
print(f"{price:.2f}")        # 3.14           2 decimal places
big = 1234567
print(f"{big:,}")            # 1,234,567      thousands separator
name = "Alex"
print(f"[{name:>10}]")       # [      Alex]   right-aligned in 10 characters
print(f"[{name:<10}]")       # [Alex      ]   left-aligned in 10 characters


# ============================================================
# 11. Don't name a variable like a built-in function
# ============================================================

# input = input("Leave an input: ")    # ❌ works once, but now "input" is your TEXT, not the function
# input("Another question: ")          # ❌ TypeError: 'str' object is not callable
#
# This mistake is called SHADOWING A BUILT-IN.
# Avoid input, print, list, str, len, type, sum and max as variable names.
