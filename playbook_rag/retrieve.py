"""A small, dependency-free BM25 retriever.

BM25 is a keyword-ranking method. It is transparent (you can see why a passage
matched), needs no embedding provider, and works well on a corpus this size.
Swapping in vector search later only means replacing this module.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from .corpus import Chunk

STOPWORDS = set(
    """a an and are as at be but by can do does for from has have how i if in into is it its
    me my of on or our should so than that the their them then there these they this to us
    was we what when where which who why will with you your s t""".split()
)


def _stem(w: str) -> str:
    for suf in ("ing", "ies", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)] + ("y" if suf == "ies" else "")
    return w


def tokenize(text: str) -> list[str]:
    return [_stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS]


@dataclass
class Hit:
    chunk: Chunk
    score: float


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        # Titles and headings are repeated so they weigh a little more than body text.
        self.docs = [tokenize(f"{c.doc_title} {c.heading} {c.heading} {c.text}") for c in chunks]
        self.tf = [Counter(d) for d in self.docs]
        self.avgdl = sum(len(d) for d in self.docs) / max(len(self.docs), 1)
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, k: int = 6) -> list[Hit]:
        q = tokenize(query)
        scores = []
        for i, tf in enumerate(self.tf):
            dl = len(self.docs[i])
            s = 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
            scores.append(s)
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        return [Hit(self.chunks[i], scores[i]) for i in ranked if scores[i] > 0]


def coverage(question: str, hits: list[Hit]) -> float:
    """Share of the question's terms found in the best-matching retrieved passage."""
    q = set(tokenize(question))
    if not q or not hits:
        return 0.0
    return max(len(q & set(tokenize(f"{h.chunk.label} {h.chunk.text}"))) / len(q) for h in hits)


# Words that say what someone wants done rather than what it is about. They match playbook
# text by accident ("write a clear problem statement"), so they don't count as evidence
# that a draft prompt is on a playbook topic.
REQUEST_WORDS = set(tokenize(
    "write writing draft create make help prepare produce give get using use about something "
    "summarise summarize please need want can could would actually some new our"
))


def topic_terms(text: str, chunk: Chunk) -> set[str]:
    """Distinct topic words a draft shares with a passage."""
    return (set(tokenize(text)) - REQUEST_WORDS) & set(tokenize(f"{chunk.label} {chunk.text}"))


def in_scope(question: str, hits: list[Hit], min_score: float, min_coverage: float) -> bool:
    """Evidence gate: only answer when retrieval found passages that match the question well.

    Two checks, because each alone is easy to fool: a high BM25 score can come from one
    rare word ("best" in "best banana bread recipe"), and high coverage can come from
    a very short question.
    """
    return bool(hits) and hits[0].score >= min_score and coverage(question, hits) >= min_coverage
