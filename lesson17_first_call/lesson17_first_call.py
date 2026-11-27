# Lesson 17: Your first OpenAI call with the Responses API
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# ❗ Running this file makes 5 REAL API calls with a small model: together well under one cent.

from pathlib import Path

import openai
from dotenv import load_dotenv
from openai import OpenAI
from openai.types.responses import ResponseOutputMessage, ResponseOutputText

ENV_FILE = Path(__file__).parent.parent / ".env"
MODEL = "gpt-4.1-mini"          # small, cheap, fast. Change it in ONE place.

_ = load_dotenv(ENV_FILE)       # returns True/False; "_ =" says "I don't need it"
client = OpenAI(timeout=30)


# ============================================================
# 1. The smallest possible call
# ============================================================

response = client.responses.create(
    model=MODEL,
    input="Say hello to a Java developer who is learning Python, in one sentence.",
)
print(response.output_text)      # Hello! Welcome to Python, where ... (different every time)

# That's it: one HTTP POST to https://api.openai.com/v1/responses.
# Java comparison: like calling a REST service with a client library instead of building the request by hand.


# ============================================================
# 2. What comes back: the Response object
# ============================================================

print(response.id)               # resp_0a1b2c...      unique id of this answer
print(response.model)            # gpt-4.1-mini-2025-04-14   the exact model version that answered
print(response.status)           # completed            (or "incomplete", "failed")
print(type(response).__name__)   # Response             a class, NOT a dict: use dots, not ["..."]

# print(response["output_text"])   # ❌ TypeError: 'Response' object is not subscriptable

# output_text is a shortcut. The full answer lives in response.output, a list of items.
# An item can be MANY types (a message, a tool call, a web search, ...), and a message part
# can be text OR a refusal. Only some types have .content / .text, so check with isinstance
# first: the type checker then knows which class it is (like instanceof + cast in Java).
for item in response.output:
    print(item.type)                                  # message
    if isinstance(item, ResponseOutputMessage):
        for part in item.content:
            if isinstance(part, ResponseOutputText):
                print(part.type, "->", part.text[:40])    # output_text -> Hello! Welcome to Python...

# for part in response.output[0].content:   # ❌ type checker error: not every item type has .content

# You will almost always just use response.output_text.


# ============================================================
# 3. Usage: how many tokens you paid for
# ============================================================

# A TOKEN is a piece of a word (~4 characters of English). You pay per token, input AND output.
usage = response.usage
if usage is not None:
    print(usage.input_tokens)    # 24    your question (+ instructions)
    print(usage.output_tokens)   # 19    the answer
    print(usage.total_tokens)    # 43
# usage can be None in some cases, so the type is "ResponseUsage | None": check before using it.
# More on tokens and money in Lesson 21.


# ============================================================
# 4. instructions: the "system prompt"
# ============================================================

# instructions = HOW the model should behave. input = WHAT you ask.
response = client.responses.create(
    model=MODEL,
    instructions="You are a grumpy pirate. Answer in one short sentence.",
    input="What is a Python list?",
)
print(response.output_text)      # Arr, a list be a row o' treasures in square brackets, ye landlubber!

# Same question, other instructions -> a completely different style.
# instructions always win over input when they disagree (that's the point of them).


# ============================================================
# 5. max_output_tokens: a hard limit on the answer length
# ============================================================

response = client.responses.create(
    model=MODEL,
    input="Explain everything about Python decorators.",
    max_output_tokens=30,        # stop after ~30 tokens (minimum is 16)
)
print(response.status)                     # incomplete   <- it was cut off
if response.incomplete_details is not None:
    print(response.incomplete_details.reason)   # max_output_tokens
print(response.output_text)                # Python decorators are a powerful feature that allow you to ...  (cut mid-sentence)

# Use it as a safety net against huge (= expensive) answers, not to make answers short.
# To make answers short, ASK for it in the instructions ("answer in two sentences").


# ============================================================
# 6. input can also be a list of messages
# ============================================================

# A plain string is a shortcut for ONE user message. The long form:
response = client.responses.create(
    model=MODEL,
    input=[
        {"role": "user", "content": "My favourite language is Java."},
        {"role": "assistant", "content": "Nice, Java is a solid choice!"},
        {"role": "user", "content": "Which language did I just say I like?"},
    ],
)
print(response.output_text)      # You said your favourite language is Java.

# The model knows "Java" ONLY because we sent the earlier messages again in this request.
# Every call starts from zero: the API has NO memory between calls.
# Lesson 19 builds a chatbot with memory using exactly this list.


# ============================================================
# 7. temperature (randomness) and other models
# ============================================================

# temperature=0   -> more focused, more repeatable
# temperature=1   -> default
# temperature=1.5 -> more creative / chaotic
#
#   client.responses.create(model=MODEL, input="...", temperature=0)
#
# ❗ The gpt-5.x models are REASONING models: they "think" first (you pay for those hidden
# reasoning tokens too) and many of them reject temperature with a BadRequestError (400).
# That's why this course uses gpt-4.1-mini for now: cheap, fast, predictable.


# ============================================================
# 8. Errors you will meet
# ============================================================

try:
    _ = client.responses.create(model="gpt-does-not-exist", input="Hi")
except openai.APIStatusError as e:
    print(e.status_code)          # 400 or 404 (depends on the error)
    print(e.message)              # Error code: 400 - The requested model 'gpt-does-not-exist' does not exist.

# Good to know: the client RETRIES by itself (2 extra tries, with a short wait) on
# 429, 5xx and connection errors. So a RateLimitError means it already failed 3 times.
# OpenAI(max_retries=5) changes that.

# The usual order (specific first, base class last):
#
#   except openai.AuthenticationError:   401  bad key
#   except openai.RateLimitError:        429  too fast OR out of credits
#   except openai.APIConnectionError:         no internet / timeout
#   except openai.APIStatusError as e:   any other error code: e.status_code, e.message
#
# AuthenticationError and RateLimitError are subclasses of APIStatusError,
# so they MUST come before it, or they would never be reached.


# ============================================================
# 9. Streaming: print the answer while it is being written
# ============================================================

# stream=True returns the answer in small pieces ("events") instead of all at once,
# like ChatGPT typing on screen.
stream = client.responses.create(
    model=MODEL,
    input="Count from 1 to 5, words only.",
    stream=True,
)
for event in stream:
    if event.type == "response.output_text.delta":
        print(event.delta, end="", flush=True)    # One, two, three, four, five.
print()

# end=""      -> don't add a newline after every piece
# flush=True  -> show it NOW, don't wait for the buffer to fill up
# You'll use this for a nicer chatbot later. For now, plain calls are enough.


# ============================================================
# 10. Old tutorials: Chat Completions
# ============================================================

# A lot of code online uses the OLDER API:
#
#   completion = client.chat.completions.create(
#       model=MODEL,
#       messages=[{"role": "system", "content": "..."}, {"role": "user", "content": "..."}],
#   )
#   print(completion.choices[0].message.content)
#
# It still works, but the Responses API (client.responses.create) is what OpenAI recommends
# for new code. When you see "messages=" and "choices[0]", that's the old style.
