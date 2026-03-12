from __future__ import annotations

import numpy as np
import pytest


class FakeSentenceTransformer:
    def __init__(self, model_name: str) -> None:
        self.model_name = model_name

    def encode(self, text: str, normalize_embeddings: bool = True):
        lowered = text.lower()
        tokens = lowered.split()

        vector = np.array(
            [
                sum(
                    word in lowered
                    for word in ["typescript", "javascript", "async", "debugging"]
                ),
                sum(
                    word in lowered
                    for word in [
                        "frustrated",
                        "upset",
                        "problem",
                        "problems",
                        "error",
                        "tricky",
                    ]
                ),
                sum(
                    word in lowered
                    for word in ["react", "architecture", "component", "project"]
                ),
                sum(
                    word in lowered
                    for word in ["feel", "feeling", "feelings", "emotion"]
                ),
                sum(word in lowered for word in ["great", "enjoy", "excited", "well"]),
                float(len(tokens) > 0),
            ],
            dtype=float,
        )

        if normalize_embeddings:
            norm = np.linalg.norm(vector)
            if norm > 0:
                vector = vector / norm

        return vector


@pytest.fixture(autouse=True)
def mock_sentence_transformer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "private_journal.embeddings.SentenceTransformer", FakeSentenceTransformer
    )
    from private_journal.embeddings import EmbeddingService

    EmbeddingService._instance = None
