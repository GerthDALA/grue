"""Chargement et validation du corpus de règles (rules/corpus.json)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel, Field

CORPUS_PATH = Path(__file__).resolve().parent.parent.parent / "rules" / "corpus.json"


class CorpusEntry(BaseModel):
    id: str
    kind: Literal["rule", "override", "note"] = "rule"
    priority: int = 100
    article: str
    archetype: Optional[str] = None
    summary_fr: str
    conditions: list[dict] = Field(default_factory=list)
    verdict: Optional[str] = None
    verdict_template_fr: Optional[str] = None
    sources: list[str]
    confidence: Literal["verified", "unverified"]


class Corpus(BaseModel):
    version: str
    note_fr: str
    entries: list[CorpusEntry]

    def by_id(self, entry_id: str) -> CorpusEntry:
        for e in self.entries:
            if e.id == entry_id:
                return e
        raise KeyError(entry_id)

    def overrides(self) -> list[CorpusEntry]:
        return sorted((e for e in self.entries if e.kind == "override"), key=lambda e: e.priority)

    def rules_for(self, archetype: str) -> list[CorpusEntry]:
        return [e for e in self.entries if e.kind == "rule" and e.archetype == archetype]

    def extract_for(self, archetype: str | None) -> str:
        """Extrait injecté aux agents : résumés + ids, jamais la loi 'de mémoire'."""
        lines = [f"[corpus v{self.version}]"]
        for e in self.entries:
            if e.kind == "note" or e.kind == "override" or (archetype and e.archetype == archetype):
                lines.append(f"- ({e.id}, art. {e.article}, {e.confidence}) {e.summary_fr}")
        return "\n".join(lines)


@lru_cache(maxsize=1)
def load_corpus() -> Corpus:
    with open(CORPUS_PATH, encoding="utf-8") as fh:
        return Corpus.model_validate(json.load(fh))
