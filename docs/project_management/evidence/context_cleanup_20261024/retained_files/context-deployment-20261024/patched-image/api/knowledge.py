"""Local, citation-first retrieval for GenomeFlow repository knowledge."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from api.config import PROJECT_ROOT

_TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9_+-]{1,}")
_CLINICAL_REQUEST_RE = re.compile(
    r"\b(diagnos|treat|therapy|therapeutic|dose|medication|prescri|patient-specific|prognos)\w*\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class KnowledgeDocument:
    source_id: str
    title: str
    relative_path: str

    @property
    def path(self) -> Path:
        return PROJECT_ROOT / self.relative_path


DOCUMENTS = (
    KnowledgeDocument("xai_acceptance", "ML, XAI & Knowledge Acceptance Standard", "docs/project_management/ml_xai_product_acceptance.md"),
    KnowledgeDocument("roadmap", "GenomeFlow Roadmap & Status", "docs/project_management/roadmap_gantt.md"),
    KnowledgeDocument("scope", "GenomeFlow Project Scope", "PROJECT_SCOPE.md"),
    KnowledgeDocument("mlops", "MLOps Design", "docs/architecture/mlops_design.md"),
    KnowledgeDocument("observability", "Observability Design", "docs/architecture/observability_design.md"),
    KnowledgeDocument("gene_resolution", "Gene Resolution & Alias Review Policy", "docs/data_governance/gene_resolution_policy.md"),
)


def _tokens(text: str) -> set[str]:
    return {token.lower() for token in _TOKEN_RE.findall(text)}


def _chunks(document: KnowledgeDocument, chunk_size: int = 900) -> list[dict[str, str]]:
    if not document.path.exists():
        return []
    text = document.path.read_text(encoding="utf-8", errors="replace")
    paragraphs = [paragraph.strip() for paragraph in text.split("\n\n") if paragraph.strip()]
    chunks: list[dict[str, str]] = []
    buffer = ""
    for paragraph in paragraphs:
        if buffer and len(buffer) + len(paragraph) + 2 > chunk_size:
            chunks.append({"text": buffer, "source_id": document.source_id, "title": document.title, "path": document.relative_path})
            buffer = ""
        buffer = f"{buffer}\n\n{paragraph}".strip()
    if buffer:
        chunks.append({"text": buffer, "source_id": document.source_id, "title": document.title, "path": document.relative_path})
    return chunks


def _repository_chunks() -> list[dict[str, str]]:
    return [chunk for document in DOCUMENTS for chunk in _chunks(document)]


def answer_repository_question(question: str, *, limit: int = 3) -> dict[str, object]:
    """Answers only from allow-listed local documents and returns supporting excerpts."""
    clean_question = " ".join(question.split())
    if _CLINICAL_REQUEST_RE.search(clean_question):
        return {
            "response_type": "safety_refusal",
            "answer": "GenomeFlow can explain its research workflow, model artifacts, and limitations, but it cannot provide diagnosis, treatment, prognosis, dosing, or patient-specific interpretation.",
            "citations": [],
        }

    question_tokens = _tokens(clean_question)
    ranked: list[tuple[float, dict[str, str]]] = []
    for chunk in _repository_chunks():
        chunk_tokens = _tokens(chunk["text"])
        overlap = len(question_tokens & chunk_tokens)
        if overlap:
            # Reward specificity without allowing a long source chunk to dominate.
            score = overlap / max(len(question_tokens), 1) + overlap / max(len(chunk_tokens), 1)
            ranked.append((score, chunk))
    ranked.sort(key=lambda item: item[0], reverse=True)

    if not ranked:
        return {
            "response_type": "not_grounded",
            "answer": "I could not find repository evidence for that question. Try asking about evaluation, SHAP, LIME, MLOps, data provenance, or the project roadmap.",
            "citations": [],
        }

    citations = []
    for score, chunk in ranked[:limit]:
        excerpt = " ".join(chunk["text"].split())
        citations.append({
            "source_id": chunk["source_id"],
            "title": chunk["title"],
            "path": chunk["path"],
            "excerpt": excerpt[:500],
            "score": round(score, 4),
        })
    source_titles = ", ".join(citation["title"] for citation in citations)
    return {
        "response_type": "grounded_repository_answer",
        "answer": f"I found relevant local project evidence in: {source_titles}. Review the cited excerpts below; this response describes the platform and does not add clinical interpretation.",
        "citations": citations,
    }
