# Lesson 1: Variables and data types
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
# Sections 6 and 7 ask for input when you run the file.


# ============================================================
# 1. Variables
# ============================================================

# In Python you just give a value a name. No type declaration, no semicolon at the end.

name = "Alex"
age = 25
height = 1.78
is_student = True

print(name)          # Alex
print(age)           # 25
print(height)        # 1.78
print(is_student)    # True

# Java comparison: String name = "Alex";
# In Python the type is worked out from the value. A variable can even hold a different type later
# (age = "twenty" is allowed), but that is usually a bad idea.
#
# Naming rules:
#   - Use snake_case: user_name, not userName.
#   - Names can't start with a number or contain spaces.
#   - Names are case-sensitive: Age and age are different variables.


# ============================================================
# 2. The four basic types
# ============================================================

#   int     whole number       42, -7
#   float   decimal number     3.14, 1.0
#   str     text (string)      "hello" or 'hello'
#   bool    true/false         True, False  (capitalized!)

# type() tells you what kind of value you have:

print(type(42))        # <class 'int'>
print(type(3.14))      # <class 'float'>
print(type("hi"))      # <class 'str'>
print(type(True))      # <class 'bool'>

# "#" starts a COMMENT. Python ignores everything after it on that line.


# ============================================================
# 3. Math
# ============================================================

a = 10
b = 3

print(a + b)     # 13
print(a - b)     # 7
print(a * b)     # 30
print(a / b)     # 3.3333333333333335   division ALWAYS gives a float
print(a // b)    # 3                    whole-number division
print(a % b)     # 1                    remainder
print(a ** b)    # 1000                 power (10 to the 3rd)


# ============================================================
# 4. Printing several things
# ============================================================

print("Name:", name, "Age:", age)        # Name: Alex Age: 25         commas add the spaces for you
print(f"{name} is {age} years old")      # Alex is 25 years old       an f-string: use this one


# ============================================================
# 5. f-strings: what the "f" does
# ============================================================

# The f turns the string into an F-STRING (short for "formatted string"). It tells Python to look
# inside the text for {} and replace what's inside with its value.

print(f"Hello, {name}!")                 # Hello, Alex!
print("Hello, {name}!")                  # Hello, {name}!    without f, the braces are just text

# You can put any expression inside the {}, not only a variable:

print(f"Next year you'll be {age + 1}")  # Next year you'll be 26
print(f"Name in caps: {name.upper()}")   # Name in caps: ALEX

# Java comparison: "Hello, " + name + "!" or String.format("Hello, %s!", name), but shorter.
# You'll use f-strings constantly when building prompts for OpenAI.


# ============================================================
# 6. Getting user input
# ============================================================

name = input("What's your name? ")
print(f"Hello, {name}!")

# input() shows the text, waits until the user types something and presses Enter,
# and gives you back what they typed.
#
# ❗ input() ALWAYS returns a string, even if the user types a number:
# age = input("Your age? ")    # the user types 25, so age is "25" (text)
# print(age + 1)               # ❌ TypeError: can only concatenate str (not "int") to str


# ============================================================
# 7. Converting types
# ============================================================

age = int(input("Your age? "))    # convert the text to an int
print(age + 1)                    # works now

price = float("9.99")    # str -> float
text = str(100)          # int -> str
num = int("42")          # str -> int
print(price, text, num)  # 9.99 100 42

# int("hello")           # ❌ ValueError: not a number
