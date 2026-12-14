# Lesson 26: Vector databases - storing and searching vectors with Chroma
# Every code snippet from the lesson, in order.
# Lines that would crash on purpose are commented out with ❌ so the file runs top to bottom.
#
# ❗ Running this file makes 3 small REAL embedding calls (less than 1/1000 of a cent).
#    It creates a folder chroma_db/ next to this file. Add "chroma_db/" to .gitignore.
#
# Install first (section 2), from the project folder:
#   .venv\Scripts\python.exe -m pip install --no-deps chromadb==1.5.9
#   .venv\Scripts\python.exe -m pip install -r lesson26_vector_db\chromadb_deps.txt

from pathlib import Path

import chromadb
from chromadb import Collection
from dotenv import load_dotenv
from lesson23_exercise_b_search import embed_texts
from lesson24_exercise_b_doc_search import Chunk, load_documents, make_chunks, preview
from openai import OpenAI

ENV_FILE = Path(__file__).parent.parent / ".env"
DOCS_DIR = Path(__file__).parent.parent / "lesson24_chunking" / "docs"
DB_DIR = Path(__file__).parent / "chroma_db"

_ = load_dotenv(ENV_FILE)
client = OpenAI(timeout=30)


# ============================================================
# 1. What's wrong with a Python list of vectors?
# ============================================================

# Until now the vectors lived in a list in memory (Lesson 24) or in index.json (Lesson 23):
#
#   1. Every program start embeds everything again, or loads a whole JSON file.
#   2. search compares the question with EVERY vector. 12 is nothing, 10 million is slow.
#   3. Text, vector, source and position are kept in separate lists that must stay in the same order.
#
# A VECTOR DATABASE solves all three. It stores each vector TOGETHER with its text and metadata,
# keeps them on disk, and searches with an index instead of checking every vector.
#
# Chroma is a vector database that runs inside your program, like SQLite: no server, just a folder.
# Java comparison: an embedded database like H2, but its main query is "find the nearest vectors".


# ============================================================
# 2. Installing it (and why it needs two commands)
# ============================================================

# Normally:  pip install chromadb
# But chromadb depends on onnxruntime, which has no version for Python 3.15 yet. pip then quietly
# picks a chromadb from 2023 that crashes on import.
#
# onnxruntime is only used to create embeddings ON YOUR COMPUTER. You create them with OpenAI,
# so you don't need it. The two commands at the top of this file:
#   --no-deps                  install chromadb itself, without its dependencies
#   -r chromadb_deps.txt       then install the dependencies from a list, minus onnxruntime
#
# pip check will say "chromadb requires onnxruntime, which is not installed". That's expected.
# On Python 3.13 or older, plain "pip install chromadb" works.


# ============================================================
# 3. The client and the collection
# ============================================================

db = chromadb.PersistentClient(path=str(DB_DIR))

collection: Collection = db.get_or_create_collection(
    name="lesson26-demo",
    embedding_function=None,
    configuration={"hnsw": {"space": "cosine"}},
)
print(collection.count())        # 0 on the first run

# What are these names?
#
#   chromadb.PersistentClient    The database connection. "Persistent": everything is saved in the folder
#                                you give it, so it is still there next time. path must be a str,
#                                so the Path (Lesson 10) is converted with str().
#   Collection                   One "table" of vectors (from the chromadb package). Each entry has an id,
#                                a vector, a text and metadata. Imported only for the type hint.
#   get_or_create_collection     Opens the collection if it exists, creates it otherwise.
#   embedding_function=None      Chroma would otherwise embed texts itself with a local model (that's what
#                                onnxruntime is for). None = "I always give you the vectors myself".
#   "space": "cosine"            How to measure closeness. Cosine, as in Lesson 23. Set when the collection
#                                is CREATED: changing it later has no effect.


# ============================================================
# 4. Adding: ids, vectors, texts, metadata
# ============================================================

# Your Lesson 24 functions: the 12 chunks of the three documents, embedded in ONE request (Lesson 23).

chunks: list[Chunk] = []
for name, text in load_documents(DOCS_DIR).items():
    chunks.extend(make_chunks(name, text, 300))
vectors, tokens = embed_texts(client, [chunk.text for chunk in chunks])

collection.upsert(
    ids=[f"{chunk.source}#{chunk.index}" for chunk in chunks],
    embeddings=[vector for vector in vectors],
    documents=[chunk.text for chunk in chunks],
    metadatas=[{"source": chunk.source, "index": chunk.index} for chunk in chunks],
)
print(collection.count())        # 12

# Four lists, one entry per chunk, in the same order:
#
#   ids          A unique name per entry, like a primary key. "handbook.txt#3" is built from
#                (source, index), so the same chunk always gets the same id.
#   embeddings   The vectors.
#   documents    The texts. Chroma gives them back with the search results.
#   metadatas    A dict per entry (Lesson 6): extra facts you can filter on later.
#                Values must be str, int, float or bool.
#
# Why "[vector for vector in vectors]" and not just "vectors"? The program is the same.
# Chroma's type hint says "a list of number sequences", and basedpyright is strict about
# list types. A list built inside the call gets Chroma's type directly.

# upsert = "update or insert": a new id is added, an existing id is replaced.
# add() also exists, but it IGNORES ids that already exist, without an error:

collection.add(ids=["handbook.txt#0"], embeddings=[vectors[1]], documents=["CHANGED?"])
print(collection.get(ids=["handbook.txt#0"])["documents"])    # ['Office Handbook\n\nOffice hours ...']  unchanged!

# So use upsert when you want changes to be saved.


# ============================================================
# 5. Searching: query
# ============================================================

question = "How much do we get back for meals on a work trip?"
question_vectors, _tokens = embed_texts(client, [question])

result = collection.query(
    query_embeddings=[question_vectors[0]],
    n_results=3,
    include=["documents", "metadatas", "distances"],
)
print(result["ids"])             # [['handbook.txt#3', 'handbook.txt#4', ...]]   the two expenses chunks, in either order

# query takes a LIST of questions and answers each one, so every field is a list of lists.
# The whole result for 1 question and n_results=3 looks like this (a dict, Lesson 6):
#
#   {
#       "ids":        [["handbook.txt#3", "handbook.txt#4", "handbook.txt#1"]],
#       "distances":  [[0.52, 0.61, 0.94]],
#       "documents":  [["Expenses for work travel ...", "equipment. Meals are ...", "The guest wifi ..."]],
#       "metadatas":  [[{"source": "handbook.txt", "index": 3},
#                       {"source": "handbook.txt", "index": 4},
#                       {"source": "handbook.txt", "index": 1}]],
#       "embeddings": None,       # None = not asked for in include=
#       ...                       # a few more keys you won't need ("uris", "data", "included")
#   }
#    outer list = one item per QUESTION     (you sent 1, so always use [0])
#    inner list = the n_results best chunks, best first
#
# Position i in every inner list belongs to the same chunk: ids[0][1], distances[0][1],
# documents[0][1] and metadatas[0][1] all describe the second-best chunk.
# include= says which fields to return. Leaving out what you don't need saves work.
#
# Chroma gives back a DISTANCE, not a similarity: 0 = same direction, bigger = further away.
# For the cosine space:   distance = 1 - cosine similarity,   so   score = 1 - distance.
#
# The fields can be None (when you leave them out of include), so the type checker wants a check:

documents, metadatas, distances = result["documents"], result["metadatas"], result["distances"]
if documents is not None and metadatas is not None and distances is not None:
    for text, meta, distance in zip(documents[0], metadatas[0], distances[0], strict=True):
        print(f"{1 - distance:.3f}  {meta['source']} #{meta['index']}  {preview(text)}")

# zip (Lesson 23) walks the three lists side by side. preview is yours from Lesson 24.


# ============================================================
# 6. Filtering with metadata: where
# ============================================================

recipe_question, _tokens = embed_texts(client, ["something quick for dinner"])

result = collection.query(
    query_embeddings=[recipe_question[0]],
    n_results=2,
    where={"source": "recipes.txt"},
)
print(result["ids"])             # [['recipes.txt#...', 'recipes.txt#...']]   only recipe chunks

# where = "only look at entries whose metadata matches". Like WHERE in SQL.
# More operators exist, for example {"index": {"$gt": 2}} ("greater than 2").


# ============================================================
# 7. Reading, counting, deleting
# ============================================================

print(collection.count())                                           # 12
print(collection.get(ids=["recipes.txt#0"])["documents"])           # ['Recipes\n\nPasta with tomato sauce: ...']

# get() is ONE level less deep than query(): no list per question, just one list per field.
#   collection.get(ids=["recipes.txt#0"]) ->
#   {"ids": ["recipes.txt#0"], "documents": ["Recipes\n\nPasta ..."],
#    "metadatas": [{"source": "recipes.txt", "index": 0}], "embeddings": None, ...}
# "documents" is Chroma's name for the TEXT field: what you passed as documents= in upsert.
print(collection.get(ids=["nope#9"])["ids"])                        # []      missing ids are simply left out

_ = collection.delete(where={"source": "recipes.txt"})              # every chunk of one file
print(collection.count())                                           # 9

# get() returns only the ids that exist. That is how you find out what is NOT stored yet:

wanted = [f"{chunk.source}#{chunk.index}" for chunk in chunks]
stored = set(collection.get(ids=wanted, include=[])["ids"])        # include=[]: only the ids
print([i for i in wanted if i not in stored])                       # ['recipes.txt#0', 'recipes.txt#1', 'recipes.txt#2']

# A set (Lesson 6) makes "in" fast, no matter how many ids there are.


# ============================================================
# 8. It is still there next time
# ============================================================

# Open the same folder again, as if the program had restarted:

db2 = chromadb.PersistentClient(path=str(DB_DIR))
print(db2.get_collection("lesson26-demo", embedding_function=None).count())    # 9
print([c.name for c in db2.list_collections()])                                # ['lesson26-demo', ...]

# Run this file a second time: section 3 prints 9 instead of 0.
# This is the end of "embed everything on every start": embed only what is missing (Exercise B).


# ============================================================
# 9. One collection per embedding model
# ============================================================

# Vectors from different models can't be compared, and they may even have a different length.
# A collection remembers the length of its first vector and rejects others:

# collection.add(ids=["x"], embeddings=[[0.1, 0.2, 0.3]])
# ❌ InvalidArgumentError: Collection expecting embedding with dimension of 1536, got 3
#
# So put the model in the collection name, e.g. "docs-text-embedding-3-small".
# Switching models then simply means a new, empty collection.


# ============================================================
# 10. Exact and approximate search
# ============================================================

# Your Lesson 23 top_k compares with every vector: EXACT, but slow for millions.
# Chroma builds an index called HNSW (Hierarchical Navigable Small World): a graph that jumps
# quickly towards the right neighbourhood instead of checking everything. It is APPROXIMATE:
# very rarely it misses a vector that would have been in the top results. In return it stays fast
# with millions of vectors. Nearly every vector database works this way.


# ============================================================
# 11. Other vector databases you will hear about
# ============================================================

#   pgvector    An extension for PostgreSQL. Good when your data already lives in Postgres.
#   Pinecone    A paid cloud service: nothing to install, scales very far.
#   Qdrant      Open source, runs as a server (or in the cloud). Strong filtering.
#   FAISS       A library from Meta for fast vector search in memory. Not a database: no texts,
#               no metadata, no saving unless you build it.
#
# The ideas are the same everywhere: ids, vectors, metadata, query by vector, filter by metadata.
