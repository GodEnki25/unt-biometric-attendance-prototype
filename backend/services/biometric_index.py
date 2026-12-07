"""In-memory exact cosine search over normalized face embeddings."""

import numpy as np

EMBEDDING_DIM = 512


class ExactIndex:
    def __init__(self):
        self.blocks = []
        self.counts = []

    def add(self, vectors):
        for vector in np.atleast_2d(vectors):
            if not self.blocks or self.counts[-1] == 4096:
                self.blocks.append(np.empty((4096, EMBEDDING_DIM), dtype=np.float32))
                self.counts.append(0)
            self.blocks[-1][self.counts[-1]] = vector
            self.counts[-1] += 1

    def matches(self, vectors, threshold):
        candidates = np.atleast_2d(vectors).T.copy()
        return any(np.any(block[:count] @ candidates >= threshold)
                   for block, count in zip(self.blocks, self.counts))

    def clear(self):
        for block in self.blocks:
            block.fill(0)
        self.blocks.clear()
        self.counts.clear()