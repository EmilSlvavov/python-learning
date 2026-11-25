# Lesson 16: OpenAI account, billing, API key and the openai package
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
# Website steps and terminal commands are shown as comments.
# Sections 5+ need the openai package (you install it in the setup). Until then they print a hint.
# Nothing in this file costs money: listing models is free.

import os
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ENV_FILE = Path(__file__).parent.parent / ".env"


# ============================================================
# 1. ChatGPT vs the OpenAI API
# ============================================================

# ChatGPT (chatgpt.com)        -> the chat app, monthly subscription
# OpenAI API (platform.openai.com) -> for programs, pay per token, SEPARATE billing
#
# A ChatGPT Plus subscription does NOT give you API credit, and the other way round.
# Same company, same login, two different products.


# ============================================================
# 2. Account and billing (WEBSITE: platform.openai.com)
# ============================================================

# 1. Sign up / log in at https://platform.openai.com
# 2. Settings -> Billing -> add a payment method -> buy credits (the minimum, about $5, is plenty)
# 3. Turn auto-recharge OFF: when the credits run out the API just stops, no surprise bills
# 4. Settings -> Limits: set a monthly budget alert (e.g. $5)
#
# How cheap is it? A short question + answer with a small model is a fraction of a cent.
# $5 is enough for every lesson in this course.


# ============================================================
# 3. Projects and API keys (WEBSITE)
# ============================================================

# A PROJECT groups keys, usage and limits. Create one: "python-learning".
# Then: Dashboard -> API keys -> "Create new secret key"
#   - Owned by: You
#   - Project: python-learning
#   - Permissions: All   (Restricted keys can block things like listing models)
#
# The key looks like:  sk-proj-AbC123...   (long, ~160 characters)
# It is shown ONCE. Copy it straight into .env. If you lose it, delete it and make a new one.
#
# Java comparison: like a database password in application.properties,
# except anyone who has it can spend YOUR money.


# ============================================================
# 4. Put the key in .env (never in a .py file)
# ============================================================

# .env (project root, ignored by git):
#   OPENAI_API_KEY=sk-proj-...your real key...
#
# .env.example (committed):
#   OPENAI_API_KEY=your-openai-key-here
#
# The name MUST be exactly OPENAI_API_KEY: the openai library looks for that name.
# No quotes and no spaces around "=" are needed.


# ============================================================
# 5. Install the openai package
# ============================================================

# TERMINAL (with the venv active):
#   python -m pip install openai
#   python -m pip freeze > requirements.txt

try:
    print(version("openai"))  # e.g. 3.55.1
except PackageNotFoundError:
    print("openai is not installed yet. Run: python -m pip install openai")


# ============================================================
# 6. The client reads OPENAI_API_KEY by itself
# ============================================================

try:
    import openai
    from dotenv import load_dotenv
    from openai import OpenAI

    # Without a key, creating the client fails immediately:
    saved = os.environ.pop("OPENAI_API_KEY", None)
    try:
        _ = OpenAI()
    except openai.OpenAIError as e:
        print(
            f"{type(e).__name__}: {e}"
        )  # OpenAIError: Missing credentials. Please pass an `api_key`, ...
    if saved is not None:
        os.environ["OPENAI_API_KEY"] = saved

    _ = load_dotenv(ENV_FILE)  # puts OPENAI_API_KEY into os.environ
    # client = OpenAI()                      # finds it automatically
    # client = OpenAI(api_key="sk-...")      # ❌ possible, but never hard-code the key
    # client = OpenAI(timeout=20)            # seconds, like timeout= in requests

except ModuleNotFoundError:
    print("Install openai and python-dotenv first.")


# ============================================================
# 7. A FREE check that the key works: list the models
# ============================================================

# The import gets its own try: if it failed, the name "openai" would not exist,
# so "except openai.OpenAIError" in the SAME try would crash (basedpyright: "possibly unbound").
# try / except / else: the else block runs only if the try block raised nothing.
try:
    import openai
    from openai import OpenAI
except ModuleNotFoundError:
    print("Install openai first.")
else:
    try:
        client = OpenAI(timeout=20)
        models = client.models.list()  # one HTTP GET, costs nothing
        ids = sorted(
            m.id for m in models
        )  # each item is a Model object with .id, .created, .owned_by
        print(len(ids), "models")  # e.g. 100 models   (your number will differ)
        print(ids[:3])  # e.g. ['babbage-002', 'chatgpt-...', 'dall-e-2']
    except openai.OpenAIError as e:
        print(
            f"Could not list models: {type(e).__name__}"
        )  # what you see before the key is in .env


# ============================================================
# 8. The openai exceptions (like requests' hierarchy in Lesson 14)
# ============================================================

# OpenAIError                         base of everything (also: missing key)
# └── APIError
#     ├── APIConnectionError          no internet / DNS / firewall
#     │   └── APITimeoutError         took longer than timeout=
#     └── APIStatusError              the server answered with an error code (.status_code)
#         ├── AuthenticationError     401  wrong or revoked key
#         ├── PermissionDeniedError   403  key not allowed to do this
#         ├── NotFoundError           404  e.g. a model name that doesn't exist
#         ├── RateLimitError          429  too many requests OR out of credits
#         └── InternalServerError     500+ OpenAI's problem, retry later
#
# Same rule as always: catch the specific ones FIRST, the base class LAST.
#
#   try:
#       ...
#   except openai.AuthenticationError:
#       print("Bad key")
#   except openai.APIConnectionError:
#       print("No connection")
#   except openai.OpenAIError as e:
#       print(f"Other error: {e}")


# ============================================================
# 9. Rate limits and tiers
# ============================================================

# Every account has limits: RPM (requests per minute) and TPM (tokens per minute).
# New accounts start on a low tier; it goes up automatically as you spend.
# Hitting a limit -> RateLimitError (429). Running out of credits ALSO gives 429
# ("insufficient_quota"), so check the billing page when you see it.
# See your limits: Settings -> Limits.


# ============================================================
# 10. The dashboard: where to look
# ============================================================

# Usage     -> how much you spent, per day and per model
# Logs      -> past requests and responses (if logging is enabled for the project)
# API keys  -> create / revoke keys, see when each was last used
# Limits    -> budget alerts, rate limits
#
# (The website layout changes from time to time. If a menu moved, look in Settings.)


# ============================================================
# 11. Safety checklist
# ============================================================

# [x] key only in .env, .env in .gitignore
# [x] auto-recharge OFF, budget alert set
# [x] key never printed in full (use mask() from Lesson 15)
# [x] if it ever leaks: revoke it on the API keys page, create a new one
