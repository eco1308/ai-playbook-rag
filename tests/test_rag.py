import re
from datetime import date
from types import SimpleNamespace as NS

import pytest

from playbook_rag import config
from playbook_rag.answer import OUT_OF_SCOPE, answer, build_request
from playbook_rag.audit import log_answer
from playbook_rag.corpus import chunk_doc, corpus_version, load_chunks, load_docs
from playbook_rag.pipeline import retrieve
from playbook_rag.retrieve import BM25, in_scope, tokenize


def test_every_doc_has_governance_metadata():
    for d in load_docs(config.CORPUS_DIR):
        assert {"title", "owner", "last_reviewed", "review_every_days"} <= d.meta.keys(), d.path
        assert isinstance(d.last_reviewed, date)


def test_chunks_are_one_per_section_with_stable_ids():
    chunks = load_chunks(config.CORPUS_DIR)
    ids = [c.chunk_id for c in chunks]
    assert len(ids) == len(set(ids)), "chunk ids must be unique"
    assert "05-governance#the-ai-register" in ids
    assert all(c.text and not c.text.startswith("# ") for c in chunks)


def test_corpus_version_is_stable():
    assert corpus_version(config.CORPUS_DIR) == corpus_version(config.CORPUS_DIR)


def test_no_confidential_names_in_corpus():
    """Names that must never be published (employers, clients) live in a local,
    git-ignored file, one per line, so the list itself is never published either."""
    terms_file = config.ROOT / ".private_terms"
    if not terms_file.exists():
        pytest.skip("no .private_terms file")
    terms = [t.strip().lower() for t in terms_file.read_text().splitlines() if t.strip()]
    text = " ".join(f"{c.doc_title} {c.text}".lower() for c in load_chunks(config.CORPUS_DIR))
    for term in terms:
        assert re.search(rf"\b{re.escape(term)}\b", text) is None, term


def test_tokenize_drops_stopwords_and_stems():
    assert tokenize("What are the pilots monitoring?") == ["pilot", "monitor"]


def test_retrieval_finds_the_right_section():
    hits = retrieve("What goes in an AI register?")
    assert hits[0].chunk.chunk_id == "05-governance#the-ai-register"


@pytest.mark.parametrize("q", ["best banana bread recipe", "who won the world cup", ""])
def test_out_of_scope_questions_never_reach_the_model(q):
    class Boom:
        @property
        def beta(self):
            raise AssertionError("model must not be called")

    ans = answer(q, retrieve(q) if q else [], client=Boom())
    assert not ans.answered and ans.text == OUT_OF_SCOPE


def test_request_sends_each_passage_as_a_cited_document():
    hits = retrieve("How do we stop an AI pilot drifting?")
    req = build_request("q", hits)
    docs = [b for b in req["messages"][0]["content"] if b["type"] == "document"]
    assert len(docs) == len(hits)
    assert all(d["citations"] == {"enabled": True} for d in docs)
    assert req["model"] == config.MODEL and req["fallbacks"] == "default"
    assert "thinking" not in req  # adaptive by default; effort is the control
    assert req["messages"][0]["content"][-1] == {"type": "text", "text": "q"}


def _fake_client(content, stop_reason="end_turn"):
    resp = NS(content=content, stop_reason=stop_reason, model=config.MODEL,
              usage=NS(input_tokens=100, output_tokens=50), _request_id="req_test")
    return NS(beta=NS(messages=NS(create=lambda **kw: resp)))


def test_answer_maps_citations_back_to_passages():
    q = "What are stop criteria for a pilot?"
    hits = retrieve(q)
    content = [
        NS(type="thinking", thinking=""),
        NS(type="text", text="Agree them before you start.",
           citations=[NS(document_index=0, cited_text="Set success criteria and stop criteria")]),
        NS(type="text", text=" Then measure a baseline.", citations=None),
    ]
    ans = answer(q, hits, client=_fake_client(content))
    assert ans.answered
    assert ans.citations[0].chunk_id == hits[0].chunk.chunk_id
    assert ans.text == "Agree them before you start.[1] Then measure a baseline."


def test_refusal_is_reported_not_shown_as_an_answer():
    q = "What are stop criteria for a pilot?"
    ans = answer(q, retrieve(q), client=_fake_client([], stop_reason="refusal"))
    assert not ans.answered and ans.stop_reason == "refusal"


def test_audit_record_versions_model_prompt_and_corpus_together(tmp_path):
    q = "What are stop criteria for a pilot?"
    ans = answer(q, retrieve(q), client=_fake_client([NS(type="text", text="x", citations=None)]))
    rec = log_answer(ans, "abc123", path=tmp_path / "audit.jsonl")
    for key in ("model_requested", "model_served", "prompt_version", "corpus_version", "retrieved", "cited"):
        assert key in rec
    assert (tmp_path / "audit.jsonl").read_text().count("\n") == 1


def test_bm25_ranks_exact_topic_first():
    from playbook_rag.corpus import Chunk
    chunks = [Chunk("a#x", "a", "A", "Cats", "cats purr"), Chunk("b#y", "b", "B", "Pilots", "pilot stop criteria")]
    assert BM25(chunks).search("stop criteria")[0].chunk.chunk_id == "b#y"
    assert in_scope("stop criteria", BM25(chunks).search("stop criteria"), 0.1, 0.4)
