# Lesson 20: Structured output - getting objects instead of text
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# ❗ Running this file makes about 8 REAL API calls with gpt-4.1-mini: together well under one cent.

import json
from pathlib import Path
from typing import Literal, cast

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.responses import ParsedResponse, ResponseOutputRefusal
from pydantic import BaseModel, Field, ValidationError

ENV_FILE = Path(__file__).parent.parent / ".env"
MODEL = "gpt-4.1-mini"

_ = load_dotenv(ENV_FILE)
client = OpenAI(timeout=30)


# ============================================================
# 1. The problem: text is hard for code to use
# ============================================================

# Lesson 18 needed normalize_label() to clean " Bug.\n" into "bug". That was ONE word.
# Now imagine pulling a name, an email, a list of skills and a city out of a message.
# You want a Python OBJECT back, not a sentence you have to pick apart.


# ============================================================
# 2. First try: ask for JSON in the prompt
# ============================================================

raw = client.responses.create(
    model=MODEL,
    input="Reply with JSON only, keys: name, age, languages. Text: 'I'm Emil, 30, I code in Java and Python.'",
    temperature=0,
    max_output_tokens=100,
).output_text
print(raw)                     # {"name": "Emil", "age": 30, "languages": ["Java", "Python"]}

person = cast(dict[str, object], json.loads(raw))     # Lesson 11 (+ cast from Lesson 19)
print(person["languages"])     # ['Java', 'Python']   <- but basedpyright only knows it's an "object"

# Usually works. But sometimes the model wraps it in a markdown code block:
fenced = '```json\n{"name": "Emil", "age": 30}\n```'
# json.loads(fenced)           # ❌ json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)

# Or a key is missing, or age comes back as "thirty". Nothing GUARANTEES the shape.
# Structured output does: you describe the shape, the API forces the model to follow it.
# The shape is described with Pydantic, so first a quick tour of that.


# ============================================================
# 3. Pydantic: classes that check their data
# ============================================================

class Person(BaseModel):
    name: str
    age: int
    languages: list[str]


emil = Person(name="Emil", age=30, languages=["Java", "Python"])
print(emil)                    # name='Emil' age=30 languages=['Java', 'Python']
print(emil.name, emil.age)     # Emil 30   <- normal attributes, autocompleted by basedpyright

# Java comparison: like a record (fields + constructor + equals + toString for free)
# plus Bean Validation (@NotNull, types checked) plus Jackson (to and from JSON).
# You only write the fields, as class-level type annotations. No __init__ needed.

ana = Person.model_validate({"name": "Ana", "age": "31", "languages": []})   # from a dict, e.g. parsed JSON
print(ana.age, type(ana.age).__name__)   # 31 int   <- "31" was converted to int
# (Person(name="Ana", age="31", ...) would also work at runtime, but basedpyright reports
#  an error there because age is typed as int. model_validate accepts any data and checks it.)


# ============================================================
# 4. Wrong data -> ValidationError
# ============================================================

try:
    _ = Person.model_validate({"name": "Ivan", "age": "thirty"})
except ValidationError as e:
    print(e.error_count())     # 2
    print(e)
# 2 validation errors for Person
# age
#   Input should be a valid integer, unable to parse string as an integer [type=int_parsing, input_value='thirty', ...]
# languages
#   Field required [type=missing, input_value={'name': 'Ivan', 'age': 'thirty'}, ...]

# It finds ALL the problems at once and says exactly which field is wrong.


# ============================================================
# 5. To and from JSON
# ============================================================

print(emil.model_dump())       # {'name': 'Emil', 'age': 30, 'languages': ['Java', 'Python']}   (a dict)
print(emil.model_dump_json())  # {"name":"Emil","age":30,"languages":["Java","Python"]}         (a str)

again = Person.model_validate_json('{"name": "Emil", "age": 30, "languages": ["Java"]}')
print(again.languages)         # ['Java']

# model_validate_json = json.loads + validation in one step, and the result is TYPED,
# so basedpyright knows again.languages is a list[str]. json.loads only gives you Any.


# ============================================================
# 6. Structured output: responses.parse(text_format=...)
# ============================================================

class Contact(BaseModel):
    name: str
    email: str
    city: str


EMAIL_TEXT = "Hi, Emil here from Sofia. Reach me at emil@example.com about the Python job."

parsed = client.responses.parse(
    model=MODEL,
    input=EMAIL_TEXT,
    instructions="Extract the contact details from the message.",
    text_format=Contact,        # <- the class itself, not an object
    temperature=0,
    max_output_tokens=200,
)
contact = parsed.output_parsed  # Contact | None
if contact is not None:
    print(contact.name, contact.email, contact.city)   # Emil emil@example.com Sofia
    print(type(contact).__name__)                      # Contact

# What happens behind the scenes:
#   1. The SDK turns Contact into a JSON Schema and sends it with the request.
#   2. The model is FORCED to produce JSON matching that schema (strict mode).
#   3. The SDK validates the JSON with Pydantic and gives you a Contact object.
# parse() is the same as create() plus those steps. All the other arguments are the same.


# ============================================================
# 7. Field descriptions, Literal, lists and nested models
# ============================================================

class Skill(BaseModel):
    name: str
    level: Literal["beginner", "intermediate", "expert"]     # Lesson 19: only these values


class Candidate(BaseModel):
    name: str
    years_of_experience: int = Field(description="Total years working as a programmer")
    skills: list[Skill]                                      # a list of nested models
    wants_remote: bool


CV_TEXT = """\
I'm Maria. I've been a developer for 6 years, mostly Java (I'd call myself an expert)
and some Python, which I'm still learning. I'd prefer to work from home."""

cv = client.responses.parse(model=MODEL, input=CV_TEXT, text_format=Candidate, temperature=0,
                            max_output_tokens=300).output_parsed
if cv is not None:
    print(cv.years_of_experience)                        # 6
    for skill in cv.skills:
        print(f"{skill.name}: {skill.level}")            # Java: expert / Python: beginner
    print(cv.wants_remote)                               # True

# Field(description=...) is sent to the model as part of the schema. The model READS it,
# so it works like a mini-instruction for that one field.
# Literal guarantees the value is one of the options, no normalize_label() needed anymore.


# ============================================================
# 8. Values that might be missing: X | None
# ============================================================

class Event(BaseModel):
    title: str
    date: str | None = Field(description="Date as YYYY-MM-DD, or null if the text doesn't say")
    location: str | None


event = client.responses.parse(model=MODEL, input="Team lunch at the Italian place, everyone welcome!",
                               text_format=Event, temperature=0, max_output_tokens=200).output_parsed
if event is not None:
    print(event)               # title='Team lunch' date=None location='the Italian place'

# In strict mode EVERY field must be present in the JSON. "Optional" means "may be null",
# so write str | None and say in the description when to use null.
# Without that the model is forced to invent something, like a made-up date.


# ============================================================
# 9. output_parsed can still be None
# ============================================================

# Two things can go wrong even with a schema:

# a) The model REFUSES (for example, a harmful request). Then output_parsed is None and
#    the answer contains a refusal message instead of JSON:
def find_refusal(response: ParsedResponse[Contact]) -> str | None:
    for item in response.output:
        if item.type == "message":
            for part in item.content:
                if isinstance(part, ResponseOutputRefusal):
                    return part.refusal
    return None


ok = client.responses.parse(model=MODEL, input=EMAIL_TEXT, text_format=Contact, max_output_tokens=200)
print(ok.output_parsed is None)    # False
print(find_refusal(ok))            # None   <- no refusal, the normal case

# b) The answer is CUT OFF by max_output_tokens. Half a JSON object is not valid JSON,
#    so parse() RAISES a pydantic ValidationError:
try:
    _ = client.responses.parse(model=MODEL, input=CV_TEXT, text_format=Candidate, max_output_tokens=16)
except ValidationError as e:
    print(f"Cut off: {e.error_count()} validation error")    # Cut off: 1 validation error

# So: always check `is not None` (basedpyright makes you anyway), give structured output
# enough room (a few hundred tokens), and catch ValidationError next to openai.OpenAIError.


# ============================================================
# 10. The Lesson 18 classifier, done the structured way
# ============================================================

class TicketLabel(BaseModel):
    label: Literal["bug", "feature", "question", "other"]
    reason: str = Field(description="One short sentence explaining the label")


ticket = client.responses.parse(
    model=MODEL,
    instructions="Classify the support ticket.",
    input="Login button does nothing on Firefox.",
    text_format=TicketLabel,
    temperature=0,
    max_output_tokens=100,
).output_parsed
if ticket is not None:
    print(ticket.label)        # bug
    print(ticket.reason)       # The button doesn't work, which is a defect.

# No few-shot examples, no cleaning, and you get a reason for free.
# (Few-shot examples can still help the model choose the RIGHT label on hard tickets.)


# ============================================================
# 11. The rules for schema classes
# ============================================================

print(json.dumps(Contact.model_json_schema(), indent=2))
# {
#   "properties": {
#     "name": {"title": "Name", "type": "string"},
#     ...
#   },
#   "required": ["name", "email", "city"],
#   "title": "Contact",
#   "type": "object"
# }

# This is (roughly) what the model sees. Rules for strict structured output:
#   - text_format must be a BaseModel class. To get a list, wrap it: class Result(BaseModel): items: list[X]
#   - every field is required. Use X | None for "may be missing".
#   - no dict[str, X] fields (keys must be known in advance). Use a list of small models instead.
#   - avoid default values in these classes. The model always sends every field anyway.
#   - keep it reasonably small: very deep or huge schemas are rejected or slow.
