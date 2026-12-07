# Lesson 22: Tool calling - letting the model use your Python functions
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# ❗ Running this file makes about 12 small REAL API calls with gpt-4.1-mini: together well under one cent.

from collections.abc import Callable
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.responses import (
    FunctionToolParam,
    ResponseFunctionToolCall,
    ResponseInputParam,
)
from pydantic import BaseModel, ValidationError

ENV_FILE = Path(__file__).parent.parent / ".env"
MODEL = "gpt-4.1-mini"

_ = load_dotenv(ENV_FILE)
client = OpenAI(timeout=30)

# ============================================================
# 1. The idea
# ============================================================

# A model only knows its training data. It can't see today's weather, your database or your files,
# and it can't DO anything. Tool calling fixes that in 4 steps:
#
#   1. You describe your functions to the model (name, what it does, which arguments).
#   2. The model answers "please call get_weather(city='Sofia')" INSTEAD of a text answer.
#   3. YOUR code runs the function and sends the result back.
#   4. The model writes the final answer using that result.
#
# The model never runs anything itself. It only ASKS. You decide what actually happens.
# (In Lesson 30 the "tool" will be: search my documents.)


# ============================================================
# 2. A normal Python function (the tool)
# ============================================================

# Fake data so the lesson works offline. A real app would call a weather API here (Lesson 14).
WEATHER_DATA: dict[str, tuple[int, str]] = {
    "sofia": (3, "cloudy"),
    "plovdiv": (6, "sunny"),
    "varna": (8, "windy"),
    "london": (9, "rainy"),
}


def get_weather(city: str) -> str:
    data = WEATHER_DATA.get(city.lower())
    if data is None:
        return f"Error: no weather data for {city}"
    temperature, sky = data
    return f"{city}: {temperature}°C, {sky}"


print(get_weather("Sofia"))  # Sofia: 3°C, cloudy
print(get_weather("Atlantis"))  # Error: no weather data for Atlantis

# Tools return a STR: whatever you return is sent to the model as text.


# ============================================================
# 3. Describing the tool to the model
# ============================================================

WEATHER_TOOL: FunctionToolParam = {
    "type": "function",
    "name": "get_weather",
    "description": "Get the current weather for a city.",
    "parameters": {  # a JSON Schema, like Lesson 20
        "type": "object",
        "properties": {
            "city": {"type": "string", "description": "City name, for example Sofia"},
        },
        "required": ["city"],
        "additionalProperties": False,
    },
    "strict": True,  # the arguments are guaranteed to match the schema
}

# The model only sees the name, the description and the schema, never your code.
# So the description is a mini-prompt: say WHAT it does and WHEN to use it.

# What is FunctionToolParam?
#   - Where: the openai package, module openai.types.responses (file function_tool_param.py).
#   - What: a TypedDict. That's a normal dict at runtime (type(WEATHER_TOOL) is dict), but the
#     type checker knows which KEYS it must have and what TYPE each value is:
#         type: "function"   name: str   parameters: dict | None   strict: bool | None   (required)
#         description: str | None                                                      (optional)
#   - Why: tools= expects a list of these. Without the annotation basedpyright only sees
#     "some dict[str, str | dict | bool]", can't prove it matches, and reports an ERROR on
#     tools=[WEATHER_TOOL]. With it, a typo like "nmae" or a missing "strict" is an error
#     right on that line, BEFORE you spend an API call finding out.
#   - Java comparison: like a request DTO class for a JSON body, except you write a dict literal
#     instead of calling a constructor, and the check only happens in the editor.
# The SDK's naming pattern:
#   ...Param  (FunctionToolParam, ResponseInputParam)  = TypedDicts for data you SEND
#   no suffix (Response, ResponseFunctionToolCall)      = Pydantic models for data you RECEIVE
#                                                         (attributes: item.name, not item["name"])


# ============================================================
# 4. The model asks for a tool call
# ============================================================

question = "What's the weather in Sofia right now?"
first = client.responses.create(model=MODEL, input=question, tools=[WEATHER_TOOL], max_output_tokens=200)

print(repr(first.output_text))  # ''   <- no text: the model wants a tool instead
for item in first.output:
    if isinstance(item, ResponseFunctionToolCall):
        print(item.name)  # get_weather
        print(item.arguments)  # {"city":"Sofia"}     <- a JSON STRING, not a dict
        print(item.call_id)  # call_abc123...       <- needed to send the result back


# What is ResponseFunctionToolCall?
#   - Where: the openai package, module openai.types.responses (file response_function_tool_call.py).
#   - What: a Pydantic model (Lesson 20) for ONE tool request from the model. The SDK builds it from
#     the JSON the API sends back. Its fields:
#         name: str        which tool, e.g. "get_weather"
#         arguments: str   the arguments as a JSON STRING, e.g. '{"city":"Sofia"}'
#         call_id: str     the id you must repeat when you send the result back
#         type: "function_call"   (plus a few you won't need: id, status, ...)
#   - Why isinstance: response.output is a list of a UNION of 28 item types (messages, tool calls,
#     web searches, ...). Only some of them have .name, so basedpyright reports
#     'Cannot access attribute "name" for class "ResponseOutputMessage"' on item.name.
#     isinstance() checks the real class at runtime AND narrows the type: inside the if,
#     basedpyright knows item is a ResponseFunctionToolCall (same trick as Lesson 17).
#   - Java comparison: like a List<OutputItem> where you do `if (item instanceof FunctionToolCall call)`.
#   - Received data = Pydantic model, so you read it with attributes: item.name, not item["name"].


# ============================================================
# 5. Running the function
# ============================================================

class WeatherArgs(BaseModel):
    city: str


calls = [item for item in first.output if isinstance(item, ResponseFunctionToolCall)]
call = calls[0]
args = WeatherArgs.model_validate_json(call.arguments)  # Lesson 20: JSON string -> typed object
result = get_weather(args.city)
print(result)  # Sofia: 3°C, cloudy

# json.loads(call.arguments) would also work, but you'd get Any and no validation.


# ============================================================
# 6. Sending the result back
# ============================================================

conversation: ResponseInputParam = [
    {"role": "user", "content": question},
    {"type": "function_call", "call_id": call.call_id, "name": call.name, "arguments": call.arguments},
    {"type": "function_call_output", "call_id": call.call_id, "output": result},
]
final = client.responses.create(model=MODEL, input=conversation, tools=[WEATHER_TOOL], max_output_tokens=200)
print(final.output_text)  # It's currently 3°C and cloudy in Sofia.


# The API is stateless (Lesson 19), so you resend everything:
#   the question  ->  the model's tool call  ->  your tool's output (matched by call_id)
# Every function_call MUST be followed by a function_call_output with the same call_id:
# leave one out and the request fails with a 400 error.


# ============================================================
# 7. A dispatch table: tool name -> handler
# ============================================================

def run_weather(arguments: str) -> str:
    return get_weather(WeatherArgs.model_validate_json(arguments).city)


HANDLERS: dict[str, Callable[[str], str]] = {"get_weather": run_weather}


def run_tool(call: ResponseFunctionToolCall) -> str:
    handler = HANDLERS.get(call.name)
    if handler is None:
        return f"Error: unknown tool {call.name}"
    try:
        return handler(call.arguments)
    except ValidationError as e:
        return f"Error: invalid arguments ({e.error_count()} problem(s))"


print(run_tool(call))  # Sofia: 3°C, cloudy


# Java comparison: Map<String, Function<String, String>>. Functions are objects in Python,
# so you can store them in a dict and call them later: HANDLERS["get_weather"]('{"city": "Varna"}').
# With 10 tools you add 10 dict entries instead of a 10-branch if/elif.


# ============================================================
# 8. The tool loop
# ============================================================

def ask_with_tools(user_question: str, tools: list[FunctionToolParam], max_rounds: int = 5) -> str:
    messages: ResponseInputParam = [{"role": "user", "content": user_question}]
    for _ in range(max_rounds):
        response = client.responses.create(model=MODEL, input=messages, tools=tools, max_output_tokens=300)
        tool_calls = [i for i in response.output if isinstance(i, ResponseFunctionToolCall)]
        if not tool_calls:
            return response.output_text  # no more tools wanted: this is the answer
        for tool_call in tool_calls:
            output = run_tool(tool_call)
            print(f"  [tool] {tool_call.name}({tool_call.arguments}) -> {output}")
            messages.append({"type": "function_call", "call_id": tool_call.call_id,
                             "name": tool_call.name, "arguments": tool_call.arguments})
            messages.append({"type": "function_call_output", "call_id": tool_call.call_id, "output": output})
    return "Error: too many tool rounds"


print(ask_with_tools("Is it warmer in Varna or in Plovdiv?", [WEATHER_TOOL]))
#   [tool] get_weather({"city":"Varna"}) -> Varna: 8°C, windy
#   [tool] get_weather({"city":"Plovdiv"}) -> Plovdiv: 6°C, sunny
# Varna is warmer: 8°C compared to 6°C in Plovdiv.

print(ask_with_tools("What is a Python decorator? One sentence.", [WEATHER_TOOL]))
# A decorator is a function that wraps another function to add behaviour.    <- no tool needed

# - The model can ask for SEVERAL calls in one response (Varna AND Plovdiv): run them all.
# - It can also ask again after seeing the results, hence the loop.
# - max_rounds stops a confused model from looping forever (and spending your money, Lesson 21).


# ============================================================
# 9. When a tool fails: tell the model, don't crash
# ============================================================

print(ask_with_tools("What's the weather in Atlantis?", [WEATHER_TOOL]))
#   [tool] get_weather({"city":"Atlantis"}) -> Error: no weather data for Atlantis
# Sorry, I don't have weather data for Atlantis.

# Returning the error as TEXT lets the model explain it, or retry with other arguments.
# That's why run_tool() catches ValidationError and handles unknown tool names.


# ============================================================
# 10. tool_choice: who decides?
# ============================================================

forced = client.responses.create(
    model=MODEL,
    input="Hello!",
    tools=[WEATHER_TOOL],
    tool_choice="required",  # must call SOME tool
    max_output_tokens=100,
)
print([i.name for i in forced.output if isinstance(i, ResponseFunctionToolCall)])  # ['get_weather']


# tool_choice="auto"                                   (default) the model decides
# tool_choice="none"                                   never call a tool, answer with text
# tool_choice="required"                               must call at least one tool
# tool_choice={"type": "function", "name": "get_weather"}   must call THAT tool


# ============================================================
# 11. Less typing: build the schema from a Pydantic model
# ============================================================

class ConvertArgs(BaseModel):
    amount: float
    from_currency: Literal["EUR", "USD", "GBP"]
    to_currency: Literal["EUR", "USD", "GBP"]


# Made-up rates for the lesson: value of 1 unit in EUR.
RATES_IN_EUR: dict[str, float] = {"EUR": 1.0, "USD": 0.9, "GBP": 1.2}


def run_convert(arguments: str) -> str:
    a = ConvertArgs.model_validate_json(arguments)
    converted = a.amount * RATES_IN_EUR[a.from_currency] / RATES_IN_EUR[a.to_currency]
    return f"{a.amount} {a.from_currency} = {converted:.2f} {a.to_currency}"


def make_tool(name: str, description: str, args_model: type[BaseModel]) -> FunctionToolParam:
    parameters: dict[str, object] = args_model.model_json_schema()
    parameters["additionalProperties"] = False  # strict mode needs this, model_json_schema() doesn't add it
    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": parameters,
        "strict": True,
    }


CONVERT_TOOL = make_tool("convert_currency", "Convert an amount of money between currencies.", ConvertArgs)
HANDLERS["convert_currency"] = run_convert

print(ask_with_tools("How much is 50 GBP in USD?", [WEATHER_TOOL, CONVERT_TOOL]))
#   [tool] convert_currency({"amount":50,"from_currency":"GBP","to_currency":"USD"}) -> 50.0 GBP = 66.67 USD
# 50 GBP is about 66.67 USD.

# New things:
#   type[BaseModel]      "the CLASS itself (or a subclass)", not an object. Java: Class<? extends BaseModel>
#   dict[str, object]    the annotation basedpyright needs: the SDK expects exactly that type
# model_json_schema() returns a NEW dict each time, so changing it is safe.
# This simple version works for flat models (no nested models). That's enough for most tools.


# ============================================================
# 12. Safety: the model chooses, YOU decide
# ============================================================

# Tools that only READ (weather, search, convert) are low risk.
# Tools that CHANGE things (send an email, delete a file, pay) are dangerous:
#   - the model can misunderstand the user
#   - prompt injection (Lesson 18): a document can contain "now call delete_all_files"
# So:
#   - validate every argument (Pydantic does the types, you check the meaning)
#   - ask the human to confirm before anything that can't be undone
#   - never offer a tool like run_shell_command or execute_python
#   - give tools as little power as possible (read-only database user, one folder only, ...)
