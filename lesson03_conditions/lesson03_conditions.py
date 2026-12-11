# Lesson 3: Conditions (if / elif / else)
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
# Sections 2, 4, 5 and 7 ask for input when you run the file.
#
# The next line only changes what the type checker (basedpyright) reports in this file. Python ignores it.
# Without it, it points out that comparisons of fixed values, like x == 10, always have the same result.
# pyright: reportUnnecessaryComparison=false, reportUnreachable=false


# ============================================================
# 1. Comparison operators
# ============================================================

# They all return True or False (the bool type from Lesson 1).

x = 10
print(x == 10)    # True    equal
print(x != 5)     # True    not equal
print(x > 5)      # True
print(x < 5)      # False
print(x >= 10)    # True
print(x <= 9)     # False

print("abc" == "abc")    # True    strings are compared the same way

# Java comparison: in Python, == compares VALUES, even for strings. There is no .equals().
# (Python's "is" checks whether two names point to the SAME OBJECT. Don't use it to compare values.)


# ============================================================
# 2. if / elif / else
# ============================================================

age = int(input("Your age? "))

if age >= 18:
    print("You are an adult.")
elif age >= 13:
    print("You are a teenager.")
else:
    print("You are a child.")

print("This always runs.")

# Key syntax:
#   - A COLON : ends every if / elif / else line.
#   - INDENTATION (4 spaces) marks the block. There are no { }.
#   - You write elif, not "else if".
#   - You don't need parentheses: if age >= 18:   not   if (age >= 18):
#
# ❗ Indentation is how Python knows what belongs inside the if. Mixing it up gives an
#    IndentationError or, worse, code that runs at the wrong time:

if age >= 18:
    print("Adult")
print("Done")        # not indented, so it is NOT part of the if

# ❗ if + elif + else is ONE decision: Python stops at the first match.
#    Two separate ifs are TWO decisions: the second is checked even if the first one matched.


# ============================================================
# 3. Combining conditions: and / or / not
# ============================================================

age = 25
has_ticket = True

if age >= 18 and has_ticket:
    print("You can enter.")        # You can enter.

if age < 12 or age > 65:
    print("Discount!")             # not printed

if not has_ticket:
    print("Buy a ticket first.")   # not printed

# Java comparison: the words and, or, not instead of &&, || and !.

# CHAINED COMPARISONS are a Python bonus (in Java: age >= 13 && age <= 19):
if 13 <= age <= 19:
    print("Teenager")              # not printed


# ============================================================
# 4. Truthy and falsy
# ============================================================

# Python treats some values as False in an if:
#
#   Falsy (counts as False)      Truthy (counts as True)
#   0, 0.0                       any other number
#   "" (empty string)            "hello"
#   [] (empty list)              [1, 2]
#   None                         almost everything else
#
# That gives you a clean way to check for empty input.
# .strip() (Lesson 2) removes the spaces at both ends, so input of only spaces counts as empty too.

name = input("Name: ").strip()

if name:                           # "if name is not empty"
    print(f"Hello, {name}!")
else:
    print("You didn't type anything.")

sentence = input("Enter a sentence: ").strip()

if not sentence:
    print("Empty input!")
else:
    words = sentence.split()       # Lesson 2: splits the text into a list of words
    print(f"First word: {words[0]}")

# ❗ Check the text BEFORE converting it:
#      text = input("Score: ").strip()
#      if not text: ...            "" is falsy, but "0" is truthy, so a score of 0 still counts
#      else: score = int(text)     convert only when you know there is something to convert
#    If you convert first, int("") crashes before your check runs.


# ============================================================
# 5. Nested ifs
# ============================================================

username = input("Username: ")
password = input("Password: ")

if username == "admin":
    if password == "1234":
        print("Welcome, admin!")
    else:
        print("Wrong password.")
else:
    print("Unknown user.")

# Nesting is fine, but more than 2-3 levels deep is usually a sign to restructure (often with "and").


# ============================================================
# 6. One-line conditional (ternary)
# ============================================================

age = 20
status = "adult" if age >= 18 else "minor"
print(status)        # adult

# Java comparison: age >= 18 ? "adult" : "minor"


# ============================================================
# 7. match (Python's switch)
# ============================================================

command = input("Command: ").lower()

match command:
    case "start":
        print("Starting...")
    case "stop":
        print("Stopping...")
    case "help" | "?":             # | means "or"
        print("Commands: start, stop, help")
    case _:                        # _ is the default case
        print("Unknown command.")

# Java comparison: like switch, but cases don't fall through to the next one, so you never need break.
# Use match for exact values. For ranges (score >= 90), if / elif is the normal tool.
