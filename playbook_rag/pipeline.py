"""The whole flow in one place: retrieve, answer or improve, log."""
from __future__ import annotations

from functools import lru_cache

from . import config
from .answer import Answer, answer
from .audit import log_answer, log_improvement
from .corpus import corpus_version, load_chunks
from .framework import Framework, load_framework
from .improve import Improvement, improve, prompt_version
from .retrieve import BM25, Hit, topic_terms


@lru_cache(maxsize=1)
def _index() -> tuple[BM25, str]:
    return BM25(load_chunks(config.CORPUS_DIR)), corpus_version(config.CORPUS_DIR)


@lru_cache(maxsize=1)
def framework() -> Framework:
    return load_framework(config.FRAMEWORK_FILE)


def retrieve(question: str, k: int | None = None) -> list[Hit]:
    return _index()[0].search(question, k or config.TOP_K)


def ask(question: str, client=None, log: bool = True) -> Answer:
    index, version = _index()
    ans = answer(question, index.search(question, config.TOP_K), client=client)
    if log:
        log_answer(ans, version)
    return ans


def guidance_for(draft: str) -> list[Hit]:
    """Playbook passages to fold into a prompt, only those that genuinely match the draft,
    so an off-topic draft ("write a birthday message") gets the framework alone.

    Drafts need a different gate from questions: they are longer and wordier, so the
    question gate's term coverage rejects good matches. Each passage must score well and
    share enough topic words (not request words like "write" or "help") with the draft."""
    return [h for h in retrieve(draft, config.IMPROVER_TOP_K)
            if h.score >= config.IMPROVER_MIN_SCORE
            and len(topic_terms(draft, h.chunk)) >= config.IMPROVER_MIN_TERMS]


def improve_prompt(draft: str, client=None, log: bool = True,
                   tier: str = "cli", caller: str = "local") -> Improvement:
    fw = framework()
    imp = improve(draft, fw, guidance_for(draft), client=client)
    if log:
        log_improvement(imp, fw, prompt_version(fw), _index()[1], tier=tier, caller=caller)
    return imp
