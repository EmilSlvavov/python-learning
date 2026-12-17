# Lesson 29: Frameworks - LangChain, LlamaIndex, and OpenAI's built-in file search
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# ❗ Needs: pip install langchain-openai langchain-text-splitters   (see section 2)
# ❗ Running this file makes REAL OpenAI calls: 2 small chat calls (LangChain) and, in sections 8-10,
#    it uploads 3 of your Lesson 27 documents to OpenAI, asks 2 questions with file search, then deletes
#    everything again. Total: a few cents at most. Embeddings stay local (Ollama).

from pathlib import Path

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter
from lesson23_exercise_b_search import embed_texts
from lesson24_exercise_a_chunking import chunk_text
from lesson24_exercise_b_doc_search import MAX_CHARS, search
from lesson25_exercise_a_prompt import NO_ANSWER, build_prompt
from lesson25_exercise_b_rag import RULES
from lesson27_exercise_a_loading import empty_pdfs, load_folder, make_doc_chunks
from openai import OpenAI

ENV_FILE = Path(__file__).parent.parent / ".env"
DOCS_DIR = Path(__file__).parent.parent / "lesson27_real_documents" / "docs"
MODEL = "gpt-4.1-mini"

_ = load_dotenv(ENV_FILE)
client = OpenAI(timeout=30)


# ============================================================
# 1. What a framework is
# ============================================================

# Over Lessons 23-28 you built every piece of a RAG program by hand:
#
#   split documents into chunks         chunk_text, make_doc_chunks     (Lessons 24, 27)
#   turn chunks into vectors            embed_texts                     (Lesson 23)
#   store and search vectors            ChunkStore                      (Lesson 26)
#   put the found chunks into a prompt  build_prompt                    (Lesson 25)
#   call the model, read the answer     ask                             (Lessons 25-26)
#
# A framework is a library that ships ready-made versions of these pieces, plus glue to connect them.
# Java comparison: Spring. You can write an HTTP server with plain sockets, or let Spring give you
# the pieces. Spring saves typing, but you must learn Spring's names and rules.
#
# The two big Python ones:
#   LangChain    a big toolbox of small pieces you connect yourself. Very flexible, many integrations.
#   LlamaIndex   focused on "ask questions about my documents". Fewer lines, more is hidden.
#
# You now know what every hidden piece does. That's the best position to judge a framework:
# you can see what it saves you and what it hides from you.


# ============================================================
# 2. Installing LangChain
# ============================================================

# LangChain is split into many small packages. You need two:
#   langchain-openai           the OpenAI model classes (it also installs langchain-core, the base)
#   langchain-text-splitters   the chunking tools
#
#   .venv\Scripts\python.exe -m pip install langchain-openai langchain-text-splitters
#
# They install fine on Python 3.15 and keep your openai version (3.59.0).
# LlamaIndex is not installed in this lesson. Section 6 only shows what its code looks like.


# ============================================================
# 3. LangChain's splitter vs your chunk_text
# ============================================================

pages = dict(load_folder(DOCS_DIR))                  # yours, Lesson 27 A: [(name, text)] -> {name: text}
page = pages["travel_policy.pdf (page 1)"]

# RecursiveCharacterTextSplitter: "recursive" because it first tries to split on paragraphs ("\n\n"),
# then lines ("\n"), then spaces, then single characters. The same idea as your chunk_text:
# paragraphs first, words when a paragraph is too long.
splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=60)
parts = splitter.split_text(page)
print([len(part) for part in parts])                 # [298, 155]
print(parts[1])
# per night in most cities and 160 euros per night in London, Paris and Zurich. Choose a hotel ...

print([len(chunk) for chunk in chunk_text(page, 300, 20)])     # [298, 193]   yours, Lesson 24 A
#
# Same result in spirit: "160" and "Paris" end up in one chunk.
# Differences:
#   chunk_overlap is in characters (60), yours is in words (20). It still cuts at spaces, never mid-word.
#   Its chunks never go over chunk_size (the overlap is counted inside the 300). Yours can.
#
# Verdict: a splitter is one of the most useful framework pieces. It handles many edge cases for free.


# ============================================================
# 4. A chat model in LangChain
# ============================================================

# ChatOpenAI wraps the OpenAI client. temperature: Lesson 17. It reads OPENAI_API_KEY like OpenAI() does.
llm = ChatOpenAI(model=MODEL, temperature=0)
message = llm.invoke("Say hello in three words.")
print(message.content)                                # Hello there, friend!   (wording may change)
print(message.usage_metadata)
#
# .invoke() returns an AIMessage (a LangChain class), not OpenAI's Response object:
#
#   AIMessage(
#       content = "Hello there, friend!",          # str: the answer text (like response.output_text)
#       usage_metadata = {                         # dict, or None if the server sent no usage
#           "input_tokens": 13,
#           "output_tokens": 5,
#           "total_tokens": 18,
#           "input_token_details": {"cache_read": 0},
#           "output_token_details": {...},
#       },
#       response_metadata = {"model_name": "gpt-4.1-mini-2025-04-14", "finish_reason": "stop", ...},
#   )
#
# Under the hood ChatOpenAI calls client.chat.completions.create, OpenAI's older endpoint.
# (Lesson 17 used client.responses.create, the newer one.) You never see that choice unless you look.


# ============================================================
# 5. Prompt templates and chains: the | operator
# ============================================================

# ChatPromptTemplate: a prompt with {placeholders}, filled in later. "system" = instructions,
# "human" = the user's message. (Lesson 18: instructions vs input.)
prompt = ChatPromptTemplate.from_messages([
    ("system", RULES),                               # your rules, Lesson 25 B
    ("human", "{prompt}"),
])

# A chain connects pieces with |. Data flows left to right, like a Unix pipe:
#   dict -> prompt fills the template -> llm calls the model -> StrOutputParser takes .content as str
# Python lets a class define what | means for it (operator overloading; Java has none).
# Read it as: prompt.then(llm).then(parser).
chain = prompt | llm | StrOutputParser()

# Your own retrieval does the searching. The chain only does the prompt + model part.
chunks = make_doc_chunks(list(pages.items()), MAX_CHARS)                  # yours, Lesson 27 A
vectors, _tokens = embed_texts(client, [chunk.text for chunk in chunks])  # yours, Lesson 23 (local Ollama)
question = "How much can a hotel in Paris cost per night?"
results = search(client, question, chunks, vectors, 3)                    # yours, Lesson 24 B

answer = chain.invoke({"prompt": build_prompt(question, results)})        # yours, Lesson 25 A
print(answer)                                        # A hotel in Paris may cost at most 160 euros per night.
print(isinstance(answer, str))                       # True
# (Its exact type is TextAccessor, LangChain's own subclass of str. Use it like any str.)

# ❌ The keys must match the {placeholders}. A wrong key crashes before any API call:
# chain.invoke({"question": "Hi"})
#   KeyError: "Input to ChatPromptTemplate is missing variables {'prompt'}. ..."


# ============================================================
# 6. LlamaIndex: the whole pipeline in five lines (read only, not installed)
# ============================================================

# This is what LlamaIndex code looks like. It needs extra packages, so it stays a comment:
#
#   from llama_index.core import SimpleDirectoryReader, VectorStoreIndex
#   documents = SimpleDirectoryReader("docs").load_data()       # read every file in the folder
#   index = VectorStoreIndex.from_documents(documents)          # chunk + embed + store, in memory
#   engine = index.as_query_engine()                            # search + prompt + model
#   print(engine.query("How much can a hotel in Paris cost per night?"))
#
# Five lines replace Lessons 24-27. What is hidden in them:
#   - the chunk size and overlap (defaults chosen for you)
#   - the embedding model (OpenAI by default, so it costs money unless you change it)
#   - the prompt text and rules sent to the model
#   - no MIN_SCORE: it always sends something to the model
# All of it can be changed, but first you must find out that it exists and what it's called.


# ============================================================
# 7. When a framework helps, and when it gets in the way
# ============================================================

# Helps when:
#   - you need many integrations: 10 vector databases, 5 model providers, PDF + Word + HTML loaders
#   - you want to swap providers: ChatOpenAI -> ChatAnthropic is one line
#   - you build bigger flows: agents, tools, multi-step chains (LangGraph, LangChain's agent library)
#
# Gets in the way when:
#   - something goes wrong: the error comes from 5 layers down, in code you didn't write
#   - you need control: your MIN_SCORE, your page labels, your test set are easy in plain code
#   - versions change: LangChain renamed and moved things many times; old tutorials often break
#
# A common path in real projects: start with a framework to try an idea fast. Keep it, or replace
# the parts that matter with plain code once you know what you need.
# Your project is small and you understand every line, so plain code is a fine choice here.


# ============================================================
# 8. OpenAI file search: RAG run by OpenAI
# ============================================================

# A third option: OpenAI does all of it for you, on their servers.
# You upload files to a "vector store" (OpenAI's version of your ChunkStore).
# OpenAI chunks, embeds and stores them. When you ask, the model searches the store by itself.
#
# Costs (check OpenAI's pricing page, prices change):
#   storage     the first 1 GB is free, then about $0.10 per GB per day
#   searching   about $2.50 per 1000 searches, plus the found chunks count as input tokens
# Privacy: your files now live on OpenAI's servers until you delete them.

vector_store = client.vector_stores.create(name="lesson29-demo")
print(vector_store.id)                               # vs_...   (a new id every run)

# A scanned PDF has no text, so OpenAI can't use it. empty_pdfs (yours, Lesson 27 A) finds those.
skip = empty_pdfs(DOCS_DIR)                          # ['scanned_receipt.pdf']
for path in sorted(DOCS_DIR.iterdir()):
    if path.name in skip:
        continue
    with path.open("rb") as file:                    # "rb": read bytes. The upload sends the raw file.
        stored = client.vector_stores.files.upload_and_poll(vector_store_id=vector_store.id, file=file)
    print(path.name, stored.status)
# coffee_machine.pdf completed
# python_notes.txt completed
# travel_policy.pdf completed
#
# upload_and_poll does two things: uploads the file, then waits ("polls") until OpenAI has finished
# chunking and embedding it. status is one of "in_progress", "completed", "failed", "cancelled".
# On "failed", stored.last_error.message says why.


# ============================================================
# 9. Asking with file search
# ============================================================

# tools: a list of things the model may use. file_search = "search these vector stores".
# max_num_results: like your K. include: also return the found chunks, so you can inspect them.
response = client.responses.create(
    model=MODEL,
    instructions=f"Answer only from the files. If they don't contain the answer, reply exactly: {NO_ANSWER}",
    input="How much can a hotel in Paris cost per night?",
    tools=[{"type": "file_search", "vector_store_ids": [vector_store.id], "max_num_results": 3}],
    include=["file_search_call.results"],
    temperature=0,
)
print(response.output_text)                          # A hotel in Paris may cost at most 160 euros per night.

# response.output is a list with TWO items now (before, it was just the message):
#
#   response.output = [
#       ResponseFileSearchToolCall(               # item 1: the search the model ran
#           type = "file_search_call",
#           queries = ["hotel cost per night Paris"],     # the model writes its own search queries
#           results = [                           # only filled because of include=[...]
#               Result(filename="travel_policy.pdf", score=0.91, text="...160 euros...", file_id="file-..."),
#               ...
#           ],
#       ),
#       ResponseOutputMessage(                    # item 2: the answer
#           type = "message",
#           content = [
#               ResponseOutputText(
#                   type = "output_text",
#                   text = "A hotel in Paris may cost at most 160 euros per night.",
#                   annotations = [              # the sources the model cited
#                       AnnotationFileCitation(type="file_citation", filename="travel_policy.pdf",
#                                              file_id="file-...", index=55),
#                   ],
#               ),
#           ],
#       ),
#   ]
#
# Getting the cited file names means walking down that structure, checking .type at each level:
cited: list[str] = []
for item in response.output:
    if item.type == "message":
        for part in item.content:
            if part.type == "output_text":
                for note in part.annotations:
                    if note.type == "file_citation" and note.filename not in cited:
                        cited.append(note.filename)
print(cited)                                         # ['travel_policy.pdf']
#
# Note: a citation names the FILE, not the page. Your own labels ("travel_policy.pdf (page 1)") are finer.

response = client.responses.create(
    model=MODEL,
    instructions=f"Answer only from the files. If they don't contain the answer, reply exactly: {NO_ANSWER}",
    input="What is the CEO's phone number?",
    tools=[{"type": "file_search", "vector_store_ids": [vector_store.id], "max_num_results": 3}],
    temperature=0,
)
print(response.output_text)                          # I don't know based on the documents.
# No MIN_SCORE here: the search always runs and always costs. Only the model's rules stop a made-up answer.


# ============================================================
# 10. Cleaning up
# ============================================================

# Deleting a vector store does NOT delete the uploaded files. They stay in your account (and count as
# storage) until you delete them too. A vector store file's id is the same as the uploaded file's id.
for stored_file in client.vector_stores.files.list(vector_store_id=vector_store.id):
    _ = client.files.delete(stored_file.id)
_ = client.vector_stores.delete(vector_store.id)
print("deleted")
#
# You can also see and delete them by hand: platform.openai.com -> Storage.


# ============================================================
# 11. Three ways to build the same thing
# ============================================================

#   By hand (Lessons 23-28)    you control everything and see everything. Most code to write.
#   Framework (LangChain)      less code, many integrations. More names to learn, more hidden.
#   File search (OpenAI)       almost no code. Least control: no MIN_SCORE, no page labels, files on
#                              OpenAI's servers, a cost per search.
#
# There's no "best" one. Your test set (Lesson 28) is how you choose: run it on each, compare
# scores, cost and speed. That's what this lesson's exercises do.
