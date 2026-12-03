# Lesson 21: Tokens, costs and errors - running the API like a professional
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# ❗ Running this file makes about 8 small REAL API calls with gpt-4.1-mini: together well under one cent.

import math
import time
from collections.abc import Callable
from pathlib import Path

import openai
from dotenv import load_dotenv
from openai import OpenAI

ENV_FILE = Path(__file__).parent.parent / ".env"
MODEL = "gpt-4.1-mini"

_ = load_dotenv(ENV_FILE)
client = OpenAI(timeout=30)


# ============================================================
# 1. What is a token?
# ============================================================

# Models don't read letters or words, they read TOKENS: common chunks of text.
#   "Hello world"        -> 2 tokens   ("Hello", " world")
#   "unbelievable"       -> 3 tokens   ("un", "belie", "vable")  (roughly)
# Rules of thumb for English: 1 token ~ 4 characters ~ 0.75 words.
# Bulgarian, code and unusual words need MORE tokens per character.

def estimate_tokens(text: str) -> int:
    return math.ceil(len(text) / 4)


print(estimate_tokens("Explain Python decorators to a Java developer."))   # 12

# Good enough for planning ("is this document 1,000 or 100,000 tokens?").
# Not good enough when you're close to a limit: then count exactly (next section).


# ============================================================
# 2. Counting exactly, BEFORE sending
# ============================================================

counted = client.responses.input_tokens.count(
    model=MODEL,
    input="Explain Python decorators to a Java developer.",
    instructions="You are a Python tutor.",
)
print(counted.input_tokens)    # 23   <- includes the instructions and a few tokens of message overhead

# This asks the API "how many input tokens would this request be?" without generating an answer.
# Takes the same model / input / instructions arguments as responses.create().


# ============================================================
# 3. Reading usage AFTER the call
# ============================================================

response = client.responses.create(model=MODEL, input="Name 3 Python web frameworks.", max_output_tokens=60)
usage = response.usage
if usage is not None:
    print(usage.input_tokens)                              # 13   what you sent
    print(usage.input_tokens_details.cached_tokens)        # 0    part of the input that was cached (section 6)
    print(usage.output_tokens)                             # 12   what the model wrote
    print(usage.output_tokens_details.reasoning_tokens)    # 0    hidden "thinking" (only gpt-5.x reasoning models)
    print(usage.total_tokens)                              # 25

# Reasoning tokens are billed as OUTPUT tokens even though you never see them.


# ============================================================
# 4. From tokens to money
# ============================================================

# Price in US dollars per 1 MILLION tokens: (input, cached input, output).
# ❗ Prices change. Check https://platform.openai.com/docs/pricing before relying on them.
PRICES: dict[str, tuple[float, float, float]] = {
    "gpt-4.1-mini": (0.40, 0.10, 1.60),
    "gpt-4o-mini": (0.15, 0.075, 0.60),
}


def cost_usd(model: str, input_tokens: int, output_tokens: int, cached_tokens: int = 0) -> float:
    input_price, cached_price, output_price = PRICES[model]      # tuple unpacking
    uncached = input_tokens - cached_tokens                      # cached tokens are part of input_tokens
    return (uncached * input_price + cached_tokens * cached_price + output_tokens * output_price) / 1_000_000


print(cost_usd("gpt-4.1-mini", 1000, 500))          # 0.0012
print(f"${cost_usd('gpt-4.1-mini', 13, 12):.6f}")   # $0.000024
# print(cost_usd("gpt-9", 10, 10))                  # ❌ KeyError: 'gpt-9'

# 1_000_000: underscores in numbers are just for readability, like in Java.
# Output tokens cost 4x more than input here, so long answers matter more than long questions.
# (For money in real accounting code you'd use decimal.Decimal instead of float. For
#  estimates like these, float is fine.)


# ============================================================
# 5. Where the money goes
# ============================================================

# 1. Chat history (Lesson 19): turn 20 resends turns 1-19. Trim it.
# 2. Long instructions: sent with EVERY request.
# 3. Long answers: limit them with max_output_tokens AND by asking ("at most 3 sentences").
# 4. Documents in the prompt: RAG (lessons 23+) sends only the relevant pieces instead of everything.
# 5. Reasoning models: thousands of hidden reasoning tokens on hard questions.

response_model = response.model
print(response_model)          # gpt-4.1-mini-2025-04-14   <- the exact version, but PRICES uses the short name
short_name = next(name for name in PRICES if response_model.startswith(name))
print(short_name)              # gpt-4.1-mini

# next(generator) returns the FIRST matching item. Java: stream().filter(...).findFirst().get()
# If nothing matches it raises StopIteration. next(generator, None) returns None instead.


# ============================================================
# 6. Prompt caching: repeated beginnings are cheaper
# ============================================================

LONG_RULES = "You are a support bot for a project management app. " * 120   # ~1,300 tokens of "rules"

for question in ["How do I add a user?", "How do I delete a project?"]:
    r = client.responses.create(model=MODEL, instructions=LONG_RULES, input=question, max_output_tokens=40)
    if r.usage is not None:
        print(r.usage.input_tokens, r.usage.input_tokens_details.cached_tokens)
# 1325 0        <- first request: nothing cached yet
# 1327 1280     <- second request: the identical beginning came from the cache

# OpenAI does this AUTOMATICALLY when the first 1,024+ tokens of a request are identical
# to a recent request. Cached input is 75% cheaper for gpt-4.1-mini (0.10 instead of 0.40).
# So put the parts that never change FIRST (instructions, examples) and the changing part LAST.


# ============================================================
# 7. The context window: a hard limit
# ============================================================

# Every model has a maximum number of tokens per request (input + output):
#   gpt-4.1-mini: about 1,000,000      gpt-4o-mini: 128,000
# Go over it and the request fails:
# _ = client.responses.create(model="gpt-4o-mini", input="word " * 200_000)
# ❌ openai.BadRequestError: Error code: 400 - Your input exceeds the context window of this model.
#    (e.code == "context_length_exceeded")
# (Don't run that one: even a failed attempt at 200,000 tokens is not something to do for fun.)

# Big context != good idea: a 500,000-token request costs about $0.20 EACH time with gpt-4.1-mini,
# and models get worse at finding details in very long inputs. That's what RAG fixes.


# ============================================================
# 8. Which errors are worth retrying?
# ============================================================

# Error                         Status   Retry?
# ----------------------------  -------  ----------------------------------------------
# APIConnectionError / Timeout  -        yes: network hiccup
# RateLimitError                429      yes, after waiting... UNLESS e.code == "insufficient_quota"
# InternalServerError           5xx      yes: OpenAI's problem, usually temporary
# AuthenticationError           401      no: wrong key, fix .env
# PermissionDeniedError         403      no: your key can't use that
# NotFoundError                 404      no: wrong model name
# BadRequestError               400      no: your request is wrong (too long, bad parameter)

try:
    _ = client.responses.create(model="gpt-does-not-exist", input="Hi", max_output_tokens=16)
except openai.APIStatusError as e:
    print(e.status_code, e.code)     # 400 model_not_found
    print(e.request_id)              # req_abc123...   <- include this when asking OpenAI support

# e.code is a short machine-readable reason ("insufficient_quota", "rate_limit_exceeded",
# "context_length_exceeded", ...). e.message is the human-readable text.
# A 429 can mean two very different things:
#   code "rate_limit_exceeded" -> too many requests per minute: wait and try again
#   code "insufficient_quota"  -> no credit left: waiting won't help, check Billing


# ============================================================
# 9. The SDK already retries for you
# ============================================================

# By default the client retries 2 times on connection errors, 408, 409, 429 and 5xx,
# waiting a bit longer each time (exponential backoff, about 0.5s, 1s, ...).
patient = OpenAI(timeout=30, max_retries=5)           # more retries
impatient = client.with_options(max_retries=0)        # a copy of client with NO retries
print(patient.max_retries, impatient.max_retries)     # 5 0

# with_options() is handy for ONE call: client.with_options(timeout=5).responses.create(...)
# The SDK's retries are invisible: your code only sees the error after the last attempt.


# ============================================================
# 10. Writing your own retry (to see it happen and control it)
# ============================================================

class TemporaryError(Exception):
    pass


attempts_so_far = 0


def flaky() -> str:
    """Fails twice, then works. Stands in for an API call."""
    global attempts_so_far
    attempts_so_far += 1
    if attempts_so_far < 3:
        raise TemporaryError(f"failure number {attempts_so_far}")
    return "success!"


def retry[T](func: Callable[[], T], retry_on: tuple[type[Exception], ...], max_attempts: int = 3,
             base_delay: float = 0.5) -> T:
    for attempt in range(1, max_attempts + 1):
        try:
            return func()
        except retry_on as e:
            if attempt == max_attempts:
                raise                                   # give up: re-raise the same error
            delay = base_delay * 2.0 ** (attempt - 1)   # 0.5, 1.0, 2.0, ...  (2.0: int ** int could be a float)
            print(f"Attempt {attempt} failed ({type(e).__name__}), retrying in {delay}s...")
            time.sleep(delay)
    raise AssertionError("unreachable")                 # keeps basedpyright happy: every path returns or raises


print(retry(flaky, (TemporaryError,)))
# Attempt 1 failed (TemporaryError), retrying in 0.5s...
# Attempt 2 failed (TemporaryError), retrying in 1.0s...
# success!

# New things here:
#   def retry[T](...) -> T      a GENERIC function. Java: <T> T retry(Supplier<T> func, ...)
#   Callable[[], T]             "a function with no parameters that returns T" (Supplier<T>)
#   except retry_on as e        except also accepts a TUPLE of exception classes
#   raise                       on its own, re-raises the error currently being handled
#   global                      needed to ASSIGN a module-level variable inside a function (avoid it in real code)

# To retry a call WITH arguments, wrap it in a lambda (a one-line anonymous function, like Java's () -> ...):
answer = retry(
    lambda: impatient.responses.create(model=MODEL, input="Say hi in one word.", max_output_tokens=16),
    (openai.APIConnectionError, openai.InternalServerError),
)
print(answer.output_text)      # Hi!


# ============================================================
# 11. A budget guard
# ============================================================

BUDGET_USD = 0.001
spent = 0.0
questions = ["What is a tuple?", "What is a set?", "What is a frozenset?", "What is a deque?"]

for q in questions:
    if spent >= BUDGET_USD:
        print(f"Budget of ${BUDGET_USD} reached, skipping: {q}")
        continue
    r = client.responses.create(model=MODEL, input=q + " One sentence.", max_output_tokens=60)
    if r.usage is not None:
        spent += cost_usd(MODEL, r.usage.input_tokens, r.usage.output_tokens,
                          r.usage.input_tokens_details.cached_tokens)
    print(f"{q} -> spent so far ${spent:.6f}")
# What is a tuple? -> spent so far $0.000045
# ...                                         (all 4 fit: $0.001 is 1/10 of a cent)

# In a real app this is what stops a bug (an endless loop calling the API) from emptying your credit.
# Also set a monthly limit on the Billing page: that's the guard that works even when your code doesn't.
