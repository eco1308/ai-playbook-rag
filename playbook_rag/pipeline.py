"""The whole RAG flow in one place: retrieve, answer, log."""
from __future__ import annotations

from functools import lru_cache

from . import config
from .answer import Answer, answer
from .audit import log_answer
from .corpus import corpus_version, load_chunks
from .retrieve import BM25, Hit


@lru_cache(maxsize=1)
def _index() -> tuple[BM25, str]:
    return BM25(load_chunks(config.CORPUS_DIR)), corpus_version(config.CORPUS_DIR)


def retrieve(question: str, k: int | None = None) -> list[Hit]:
    return _index()[0].search(question, k or config.TOP_K)


def ask(question: str, client=None, log: bool = True) -> Answer:
    index, version = _index()
    ans = answer(question, index.search(question, config.TOP_K), client=client)
    if log:
        log_answer(ans, version)
    return ans
