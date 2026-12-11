# Lesson 6: Dictionaries
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# This lesson matters a lot for your goal:
# every OpenAI request and response is built from dictionaries and lists.
#
# The next line only changes what the type checker (basedpyright) reports in this file. Python ignores it.
# pyright: reportAny=false, reportExplicitAny=false, reportUnknownArgumentType=false

from typing import Any    # "Any" = "could be any type". Only for the type checker, used in section 6.


# ============================================================
# 1. What a dictionary is
# ============================================================

# A dictionary stores KEY -> VALUE pairs in {}.
# The keys are usually strings, and the values can be anything.

person = {
    "name": "Alex",
    "age": 25,
    "city": "Sofia",
}

print(person["name"])     # Alex
print(len(person))        # 3

# Java comparison: like HashMap<String, Object>, but built in, with simpler syntax.
# It also keeps the order in which you inserted the items.


# ============================================================
# 2. Reading values safely
# ============================================================

# print(person["email"])            # ❌ KeyError: the key doesn't exist

print(person.get("email"))          # None      no crash
print(person.get("email", "N/A"))   # N/A       your own default value

if "email" in person:               # "in" checks the KEYS
    print(person["email"])

# With API responses you'll use .get() constantly, because a field might be missing.


# ============================================================
# 3. Adding, changing, removing
# ============================================================

person["email"] = "alex@mail.com"    # add a new key
person["age"] = 26                   # change an existing one (same syntax)

del person["city"]                   # remove (KeyError if missing)
email = person.pop("email")          # remove AND return the value
print(email)                         # alex@mail.com
_ = person.pop("phone", None)        # remove if present, no crash otherwise
# "_ = ..." means "I don't need this result". It keeps the type checker quiet.

person.update({"age": 27, "job": "dev"})    # change or add several at once
print(person)                        # {'name': 'Alex', 'age': 27, 'job': 'dev'}


# ============================================================
# 4. Looping over a dictionary
# ============================================================

scores = {"Alex": 85, "Sam": 92, "Jo": 78}

for name in scores:                  # loops over the KEYS
    print(name)

for score in scores.values():        # just the values
    print(score)

for name, score in scores.items():   # keys AND values: the one you'll use most
    print(f"{name}: {score}")

print(list(scores.keys()))                        # ['Alex', 'Sam', 'Jo']
print(sum(scores.values()))                       # 255
print(max(scores, key=lambda name: scores[name])) # Sam    the key with the highest value

# "lambda name: scores[name]" is a tiny unnamed function: "given a name, return its score".
# max() compares those scores, but returns the name. More about lambda in section 6.
# You'll also see the shorter max(scores, key=scores.get). It runs fine, but basedpyright rejects it,
# because .get() could return None.


# ============================================================
# 5. Counting with a dictionary (a classic pattern)
# ============================================================

text = "the cat and the dog and the bird"
counts: dict[str, int] = {}      # "str keys, int values": an optional note, explained in Lesson 7

for word in text.split():        # split (Lesson 2): a list of words
    counts[word] = counts.get(word, 0) + 1

print(counts)    # {'the': 3, 'cat': 1, 'and': 2, 'dog': 1, 'bird': 1}

# counts.get(word, 0) means: "the current count, or 0 if this word is new".


# ============================================================
# 6. Nested data (this is what APIs look like)
# ============================================================

# --- A list of dictionaries ---

students: list[dict[str, Any]] = [
    {"name": "Alex", "grade": 85},
    {"name": "Sam", "grade": 92},
    {"name": "Jo", "grade": 78},
]

for s in students:
    print(f"{s['name']} got {s['grade']}")

best = max(students, key=lambda s: s["grade"])
print(best["name"])    # Sam

# lambda s: s["grade"] means "given s, return s["grade"]". Java has the same idea: s -> s.get("grade")
#
# Quotes inside f-strings: if the f-string uses ", use ' for the keys inside it: f"{s['name']}"

# --- A dictionary inside a dictionary ---

user: dict[str, Any] = {
    "name": "Alex",
    "address": {"city": "Sofia", "zip": "1000"},
    "skills": ["python", "java"],
}

print(user["address"]["city"])    # Sofia
print(user["skills"][0])          # python
user["skills"].append("sql")
print(user["skills"])             # ['python', 'java', 'sql']

# --- What this looks like with OpenAI ---

# This is the actual shape of a chat conversation you'll send to OpenAI:

messages = [
    {"role": "system", "content": "You are a helpful assistant."},
    {"role": "user", "content": "What is Python?"},
    {"role": "assistant", "content": "Python is a programming language..."},
    {"role": "user", "content": "Is it hard to learn?"},
]

messages.append({"role": "user", "content": "Thanks!"})

for msg in messages:
    print(f"[{msg['role']}] {msg['content']}")

# A simplified response from an API looks like this:

response: dict[str, Any] = {
    "id": "resp_123",
    "output": [                                            # a LIST
        {                                                  # item 0: a whole DICTIONARY
            "type": "message",
            "content": [                                   # a LIST
                {"type": "text", "text": "Hello there!"}   # item 0: a DICTIONARY
            ],
        }
    ],
    "usage": {"input_tokens": 12, "output_tokens": 4},
}

# Why "dict[str, Any]"? The values here are a mix: text, a list, another dictionary.
# The note tells the type checker "string keys, anything as values". Without it, basedpyright
# can't tell what ["output"] is and reports errors, even though the code runs fine.

print(response["output"][0]["content"][0]["text"])    # Hello there!
print(response["usage"]["output_tokens"])             # 4

# How to read a path like that: there are two kinds of brackets.
#   on a LIST:        [0]          the item at POSITION 0
#   on a DICTIONARY:  ["content"]  the value for the key NAMED "content"
#
# The order inside a dictionary doesn't matter: ["content"] opens the drawer with that label,
# and "type" is simply another drawer you didn't ask for. One step at a time:

step1 = response["output"]
print(step1)         # a LIST with one item

step2 = step1[0]
print(step2)         # the whole first item: a DICTIONARY with the keys "type" and "content"

step3 = step2["content"]
print(step3)         # [{'type': 'text', 'text': 'Hello there!'}]      a LIST

step4 = step3[0]
print(step4)         # {'type': 'text', 'text': 'Hello there!'}        a DICTIONARY

step5 = step4["text"]
print(step5)         # Hello there!

# Tip: when you don't know what something is, print its type().
print(type(step2))   # <class 'dict'>   so use ["key"]
print(type(step3))   # <class 'list'>   so use [0], [1], ...

# Reading paths like this is the main skill for working with APIs.


# ============================================================
# 7. Dictionary comprehensions
# ============================================================

# The same idea as list comprehensions (Lesson 5), with key: value.

names = ["alex", "sam", "jo"]
lengths = {name: len(name) for name in names}
print(lengths)                                       # {'alex': 4, 'sam': 3, 'jo': 2}

prices = {"apple": 1.2, "banana": 0.5, "cherry": 3.0}
cheap = {k: v for k, v in prices.items() if v < 2}
print(cheap)                                         # {'apple': 1.2, 'banana': 0.5}


# ============================================================
# 8. Sets (a quick bonus)
# ============================================================

# A SET is a collection of unique items with no order.

tags = {"python", "ai", "python", "rag"}
print(tags)                    # {'python', 'ai', 'rag'}    duplicate removed, order can differ

unique = list(set([1, 2, 2, 3, 3, 3]))
print(unique)                  # [1, 2, 3]
print("ai" in tags)            # True, and very fast to check

# ❗ {} is an empty DICTIONARY, not a set. An empty set is set().
