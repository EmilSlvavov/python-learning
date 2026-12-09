from math import sqrt

Vector = list[float]


def dot(a: Vector, b: Vector) -> float:
    total = 0.0
    for x, y in zip(a, b, strict=True):
        total += x * y
    return total


def norm(a: Vector) -> float:
    return sqrt(dot(a, a))


def normalize(a: Vector) -> Vector:
    vector = Vector()
    for dimension in a:
        if dimension != 0.0:
            vector.append(dimension / norm(a))
        else:
            vector.append(0.0)
    return vector


def cosine_similarity(a: Vector, b: Vector) -> float:
    if norm(a) == 0 or norm(b) == 0:
        return 0.0
    return dot(a, b) / (norm(a) * norm(b))


def rank(query: Vector, vectors: list[Vector]) -> list[tuple[int, float]]:
    results: list[float] = []
    for vector in vectors:
        similarity = cosine_similarity(query, vector)
        results.append(similarity)
    ranked = [(index, score) for index, score in enumerate(results)]
    ranked.sort(key=lambda x: x[1], reverse=True)
    return ranked


def top_k(query: Vector, vectors: list[Vector], k: int) -> list[tuple[int, float]]:
    if k <= 0:
        return []
    ranked = rank(query, vectors)
    return ranked[:k]


def most_similar_pair(vectors: list[Vector]) -> tuple[int, int, float]:
    if len(vectors) < 2:
        raise ValueError
    best_pair = (0, 1, cosine_similarity(vectors[0],vectors[1]))
    for i, first_vector in enumerate(vectors[:-1]):
        for j, second_vector in enumerate(vectors[i+1:], start=i + 1):
            similarity = cosine_similarity(first_vector, second_vector)
            if similarity == 1:
                return (i, j, similarity)
            if best_pair[2] < similarity:
                best_pair = (i, j, similarity)
    return best_pair
