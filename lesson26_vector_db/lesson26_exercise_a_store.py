from pathlib import Path

import chromadb
from chromadb import Collection
from lesson23_exercise_a_vectors import Vector
from lesson24_exercise_b_doc_search import Chunk


def chunk_id(chunk: Chunk) -> str:
    return f"{chunk.source}#{chunk.index}"


class ChunkStore:
    def __init__(self, path: Path, name: str) -> None:
        client = chromadb.PersistentClient(path=str(path))
        self.collection: Collection = client.get_or_create_collection(
            name=name,
            embedding_function=None,
            configuration={"hnsw": {"space": "cosine"}},
        )


    def count(self) -> int:
        return self.collection.count()

    
    def missing(self, chunks: list[Chunk]) -> list[Chunk]:
        if not chunks:
            return []
        sorted = set(self.collection.get(ids=[chunk_id(chunk) for chunk in chunks], include=[])["ids"])
        return [chunk for chunk in chunks if chunk_id(chunk) not in sorted]


    def add(self, chunks: list[Chunk], vectors: list[Vector]) -> None:
        if len(chunks) != len(vectors):
            raise ValueError
        if not chunks:
            return
        self.collection.upsert(
            ids=[f"{chunk.source}#{chunk.index}" for chunk in chunks],
            embeddings=[vector for vector in vectors],
            documents=[chunk.text for chunk in chunks],
            metadatas=[{"source": chunk.source, "index": chunk.index} for chunk in chunks],
        )


    def search(self, query_vector: Vector, k: int, source: str | None = None) -> list[tuple[float, Chunk]]:
        if k <= 0 or self.count() <= 0:
            return []
        results = self.collection.query(
            query_embeddings=query_vector,
            n_results=k,
            include=["documents", "metadatas", "distances"],
            where={"source": source} if source is not None else None)
        if results["documents"] is None or results["metadatas"] is None or results["distances"] is None:
            return []
        docs, metas, dists = results["documents"][0], results["metadatas"][0], results["distances"][0]
        found: list[tuple[float, Chunk]] = []
        for text, meta, dist in zip(docs, metas, dists, strict=True):
            found.append((1 - dist, Chunk(source=str(meta["source"]), index=int(str(meta["index"])), text=text)))
        return found


    def delete_source(self, source: str) -> None:
        _ = self.collection.delete(
            where={"source": source}
        )
