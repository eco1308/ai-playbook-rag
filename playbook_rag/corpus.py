"""Load the playbook markdown files and split them into section-sized chunks."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path


@dataclass
class Doc:
    path: Path
    title: str
    meta: dict
    body: str

    @property
    def doc_id(self) -> str:
        return self.path.stem

    @property
    def last_reviewed(self) -> date | None:
        v = self.meta.get("last_reviewed")
        return date.fromisoformat(v) if v else None

    @property
    def review_every_days(self) -> int:
        return int(self.meta.get("review_every_days", 180))


@dataclass
class Chunk:
    chunk_id: str  # e.g. "05-governance#the-ai-register"
    doc_id: str
    doc_title: str
    heading: str
    text: str
    meta: dict = field(default_factory=dict)

    @property
    def label(self) -> str:
        return f"{self.doc_title} > {self.heading}" if self.heading else self.doc_title


def _parse_frontmatter(raw: str) -> tuple[dict, str]:
    if not raw.startswith("---"):
        return {}, raw
    _, fm, body = raw.split("---", 2)
    meta = {}
    for line in fm.strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"')
    return meta, body.lstrip()


def load_docs(corpus_dir: Path) -> list[Doc]:
    docs = []
    for path in sorted(Path(corpus_dir).glob("*.md")):
        meta, body = _parse_frontmatter(path.read_text(encoding="utf-8"))
        docs.append(Doc(path=path, title=meta.get("title", path.stem), meta=meta, body=body))
    return docs


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def chunk_doc(doc: Doc) -> list[Chunk]:
    """One chunk per '## ' section. Text before the first section is kept as an intro chunk."""
    chunks: list[Chunk] = []
    heading, lines = "", []

    def flush():
        text = "\n".join(lines).strip()
        # Drop the H1 line; the title travels with the chunk anyway.
        text = re.sub(r"^# .*\n?", "", text).strip()
        if text:
            cid = f"{doc.doc_id}#{_slug(heading) or 'intro'}"
            chunks.append(Chunk(cid, doc.doc_id, doc.title, heading, text, doc.meta))

    for line in doc.body.splitlines():
        if line.startswith("## "):
            flush()
            heading, lines = line[3:].strip(), []
        else:
            lines.append(line)
    flush()
    return chunks


def load_chunks(corpus_dir: Path) -> list[Chunk]:
    return [c for d in load_docs(corpus_dir) for c in chunk_doc(d)]


def corpus_version(corpus_dir: Path) -> str:
    """Content hash of the knowledge base, logged with every answer."""
    h = hashlib.sha256()
    for path in sorted(Path(corpus_dir).glob("*.md")):
        h.update(path.name.encode())
        h.update(path.read_bytes())
    return h.hexdigest()[:12]
