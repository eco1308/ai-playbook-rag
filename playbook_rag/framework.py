"""Load the prompt framework from a Markdown file.

The framework is content, not code: it lives in `framework/prompt-framework.md`
with the same governance front matter as the playbook (owner, review date), so
changing the method means editing a Markdown file, not Python.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from .corpus import _parse_frontmatter

ASK_PREFIX = "ask if missing:"


@dataclass
class Element:
    label: str
    description: str
    question: str


@dataclass
class Framework:
    name: str
    intro: str
    elements: list[Element]
    meta: dict
    version: str

    @property
    def labels(self) -> list[str]:
        return [e.label for e in self.elements]


def load_framework(path: Path) -> Framework:
    raw = Path(path).read_text(encoding="utf-8")
    meta, body = _parse_frontmatter(raw)
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)  # editing notes are for people only
    intro_lines: list[str] = []
    elements: list[Element] = []
    label, desc, question = None, [], ""

    def flush():
        if label:
            elements.append(Element(label, " ".join(desc).strip(), question))

    for line in body.splitlines():
        if line.startswith("## "):
            flush()
            label, desc, question = line[3:].strip(), [], ""
        elif label is None:
            if not line.startswith("# "):
                intro_lines.append(line)
        elif line.strip().lower().startswith(ASK_PREFIX):
            question = line.strip()[len(ASK_PREFIX):].strip()
        elif line.strip():
            desc.append(line.strip())
    flush()

    if not elements:
        raise ValueError(f"{path}: no '## ' elements found in the framework")
    return Framework(
        name=meta.get("name") or meta.get("title") or "the prompt framework",
        intro="\n".join(intro_lines).strip(),
        elements=elements,
        meta=meta,
        version=hashlib.sha256(raw.encode()).hexdigest()[:12],
    )
