# Lesson 19: A chatbot with memory
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# ❗ Running this file makes about 15 REAL API calls with gpt-4.1-mini: together well under one cent.

import json
from pathlib import Path
from typing import Literal, cast

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.responses import ResponseInputParam

ENV_FILE = Path(__file__).parent.parent / ".env"
MODEL = "gpt-4.1-mini"

_ = load_dotenv(ENV_FILE)
client = OpenAI(timeout=30)


# ============================================================
# 1. The problem: every call starts from zero
# ============================================================

first = client.responses.create(model=MODEL, input="Hi! My name is Emil.", max_output_tokens=100)
print(first.output_text)       # Nice to meet you, Emil! How can I help?

second = client.responses.create(model=MODEL, input="What is my name?", max_output_tokens=100)
print(second.output_text)      # I'm sorry, I don't know your name.

# Lesson 17: the API is STATELESS. The second request has no idea the first one happened.
# Java comparison: like a REST endpoint with no session. Every request must carry what it needs.


# ============================================================
# 2. Memory = you send the whole conversation every time
# ============================================================

history: ResponseInputParam = []

history.append({"role": "user", "content": "Hi! My name is Emil."})
r1 = client.responses.create(model=MODEL, input=history, max_output_tokens=100)
history.append({"role": "assistant", "content": r1.output_text})     # <- remember the answer too

history.append({"role": "user", "content": "What is my name?"})
r2 = client.responses.create(model=MODEL, input=history, max_output_tokens=100)
history.append({"role": "assistant", "content": r2.output_text})
print(r2.output_text)          # Your name is Emil.

print(len(history))            # 4  (user, assistant, user, assistant)

# The model doesn't "remember" anything. It READS the whole conversation again every turn.
# This is the same list format as the few-shot examples from Lesson 18, section 7,
# except now the earlier messages are real ones instead of made-up examples.


# ============================================================
# 3. One turn = 4 steps: add user, call, read, add assistant
# ============================================================

def chat_turn(messages: ResponseInputParam, text: str) -> str:
    messages.append({"role": "user", "content": text})
    response = client.responses.create(model=MODEL, input=messages, max_output_tokens=200)
    reply = response.output_text
    messages.append({"role": "assistant", "content": reply})
    return reply


talk: ResponseInputParam = []
print(chat_turn(talk, "I'm learning Python. My favourite language so far is Java."))
print(chat_turn(talk, "Which language did I say I like?"))     # Java
print(len(talk))               # 4

# chat_turn CHANGES the list you pass in (lists are passed by reference, like Java objects).
# That's on purpose here: the caller keeps the history between turns.


# ============================================================
# 4. The catch: every turn costs more
# ============================================================

growing: ResponseInputParam = []
for question in ["What is a list?", "And a tuple?", "And a set?", "Which one is fastest for lookup?"]:
    growing.append({"role": "user", "content": question})
    response = client.responses.create(model=MODEL, input=growing, max_output_tokens=150)
    growing.append({"role": "assistant", "content": response.output_text})
    if response.usage is not None:
        print(f"{len(growing):>2} messages -> {response.usage.input_tokens} input tokens")
#  2 messages -> 11 input tokens
#  4 messages -> 160 input tokens
#  6 messages -> 310 input tokens
#  8 messages -> 460 input tokens     <- you pay for the WHOLE history on every turn

# A long chat gets slower and more expensive, and every model has a maximum context size.
# So real chatbots forget the oldest messages: next section.


# ============================================================
# 5. Trimming: keep only the last N messages
# ============================================================

def trim(messages: ResponseInputParam, max_messages: int) -> ResponseInputParam:
    return messages[-max_messages:]


print(len(trim(growing, 4)))   # 4  (the last 2 questions + their 2 answers)
print(len(trim(growing, 100))) # 8  (fewer than 100, nothing is dropped)

# Slicing with a negative start = "the last N". It never crashes, even if N > len.
# Keep the history starting with a USER message: an answer without its question confuses
# the model. With an even N and strict user/assistant pairs that happens automatically,
# but if N is odd, the first kept message is an assistant answer (the exercise handles this).
# Lesson 21 trims by TOKENS instead of message count.


# ============================================================
# 6. Literal: a str that may only be certain values
# ============================================================

Role = Literal["user", "assistant"]


def describe(role: Role) -> str:
    return "You" if role == "user" else "Bot"


print(describe("user"))        # You
print(describe("assistant"))   # Bot
# print(describe("admin"))     # ❌ basedpyright error: "admin" is not assignable to Literal['user', 'assistant']
#                              #    (Python itself would still run it. Types are only checked by the editor.)

# Java comparison: a lightweight enum, but the values are plain strings.
# `Role = ...` is a TYPE ALIAS: a new name for a type, like a typedef. The SDK uses this
# for "role" internally, which is why a plain str variable isn't accepted there.

pairs: list[tuple[Role, str]] = [("user", "Hi"), ("assistant", "Hello!")]
as_input: ResponseInputParam = [{"role": role, "content": content} for role, content in pairs]
print(as_input)                # [{'role': 'user', 'content': 'Hi'}, {'role': 'assistant', 'content': 'Hello!'}]

# Narrowing a plain str to the Literal (needed when reading from a file):
raw_role: str = "assistant"
if raw_role in ("user", "assistant"):
    print(describe(raw_role))  # Bot   <- inside the if, basedpyright knows it's a Role


# ============================================================
# 7. instructions are NOT part of the history
# ============================================================

BOT_RULES = "You are a friendly Python tutor. Answer in at most 2 sentences."

chat: ResponseInputParam = [{"role": "user", "content": "What is a dict?"}]
reply = client.responses.create(model=MODEL, instructions=BOT_RULES, input=chat, max_output_tokens=150)
print(reply.output_text)       # A dict stores key-value pairs, like a HashMap in Java. ...

# Pass instructions on EVERY call. Keep them out of the history list, so trimming
# never throws your rules away.


# ============================================================
# 8. The other way: previous_response_id (OpenAI keeps the history)
# ============================================================

a = client.responses.create(model=MODEL, input="Hi! My name is Emil.", max_output_tokens=100)
b = client.responses.create(
    model=MODEL,
    input="What is my name?",
    previous_response_id=a.id,       # "continue from that response"
    max_output_tokens=100,
)
print(b.output_text)           # Your name is Emil.

# OpenAI stores every response for 30 days (store=True is the default) and chains them for you.
# You only send the NEW message, but you are STILL billed for the whole history as input tokens.
# ❗ instructions are not carried over to the next response: pass them again every call.

# ResponseInputParam list (sections 2-5)    | previous_response_id
# -----------------------------------------|------------------------------------------
# you hold the history in your program     | OpenAI holds it
# you can trim, edit, save it to a file    | you can't trim or edit it
# works with store=False                   | needs the stored responses
# more code                                | less code
#
# This course uses the list: it shows what really happens and you control the cost.

# _ = client.responses.create(model=MODEL, input="Hi", previous_response_id="resp_doesnotexist")
# ❌ openai.BadRequestError: Error code: 400 - Previous response with id 'resp_doesnotexist' not found.


# ============================================================
# 9. Streaming a chat reply (and still remembering it)
# ============================================================

streamed: ResponseInputParam = [{"role": "user", "content": "Count from 1 to 5, separated by commas."}]
parts: list[str] = []
stream = client.responses.create(model=MODEL, input=streamed, max_output_tokens=50, stream=True)
print("Bot: ", end="")
for event in stream:
    if event.type == "response.output_text.delta":
        print(event.delta, end="", flush=True)
        parts.append(event.delta)
print()
streamed.append({"role": "assistant", "content": "".join(parts)})
print(streamed[-1])            # {'role': 'assistant', 'content': '1, 2, 3, 4, 5'}

# Collect the pieces in a list and "".join() them at the end. Like StringBuilder in Java,
# this is faster than doing text += piece in a loop.


# ============================================================
# 10. Saving and loading a conversation (Lesson 11: json)
# ============================================================

HISTORY_FILE = Path(__file__).parent / "demo_history.json"

saved_pairs: list[tuple[Role, str]] = [("user", "My name is Emil."), ("assistant", "Nice to meet you, Emil!")]
with open(HISTORY_FILE, "w", encoding="utf-8") as f:
    json.dump([{"role": role, "content": content} for role, content in saved_pairs], f, indent=2)

with open(HISTORY_FILE, encoding="utf-8") as f:
    data = cast(list[dict[str, str]], json.load(f))

# json.load returns Any (it can't know what's in the file). cast() tells basedpyright
# "trust me, it's this type". Like a Java cast, but it checks NOTHING at runtime:
# if the file contains something else, you only find out when the code uses it.

loaded: list[tuple[Role, str]] = []
for item in data:
    role = item["role"]
    if role in ("user", "assistant"):               # narrows str -> Role (section 6)
        loaded.append((role, item["content"]))
print(loaded == saved_pairs)   # True

HISTORY_FILE.unlink()          # delete the demo file again

# A saved chat can contain private things. Add such files to .gitignore, like .env.


# ============================================================
# 11. Putting it together: a tiny chat loop
# ============================================================

def run_chat() -> None:
    messages: ResponseInputParam = []
    print("Chat started. Type 'quit' to exit.")
    while True:
        text = input("You: ").strip()
        if text.lower() == "quit":
            break
        if not text:
            continue
        messages.append({"role": "user", "content": text})
        response = client.responses.create(model=MODEL, instructions=BOT_RULES, input=messages[-10:],
                                           max_output_tokens=300)
        messages.append({"role": "assistant", "content": response.output_text})
        print(f"Bot: {response.output_text}")


# run_chat()      # uncomment to try it (it waits for your input, so it's off by default)
# The exercises turn this into a proper chatbot: a memory class, commands, error handling, saving.
