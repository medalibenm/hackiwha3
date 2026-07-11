"""Deterministic test doubles for the AI layer."""

import hashlib
import math


def fake_embedding(text: str) -> list[float]:
    """Bag-of-words hash embedding: texts sharing most words get high cosine
    similarity, unrelated texts stay near-orthogonal. Deterministic."""
    vec = [0.0] * 1024
    for word in text.lower().split():
        digest = int(hashlib.md5(word.encode()).hexdigest(), 16)
        index = digest % 1024
        sign = 1.0 if (digest >> 12) % 2 == 0 else -1.0
        vec[index] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


async def fake_embed_text(text: str) -> list[float]:
    return fake_embedding(text)
