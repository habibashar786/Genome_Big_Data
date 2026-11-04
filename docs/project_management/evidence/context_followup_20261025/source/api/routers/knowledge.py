"""Grounded repository-knowledge API with clinical safety guardrails."""

from fastapi import APIRouter

from api.knowledge import answer_repository_question
from api.schemas import KnowledgeCitation, KnowledgeQueryRequest, KnowledgeQueryResponse

router = APIRouter(prefix="/knowledge", tags=["Grounded Platform Knowledge"])


@router.post("/ask", response_model=KnowledgeQueryResponse)
def ask_platform_knowledge(payload: KnowledgeQueryRequest) -> KnowledgeQueryResponse:
    """Retrieves allow-listed local project evidence for a non-clinical question."""
    result = answer_repository_question(payload.question)
    return KnowledgeQueryResponse(
        response_type=result["response_type"],
        answer=result["answer"],
        citations=[KnowledgeCitation(**citation) for citation in result["citations"]],
        disclaimer="Repository-grounded research information only. It is not medical advice and does not establish diagnosis, treatment, causality, efficacy, or safety.",
    )
