"""
Pydantic Request & Response Schemas for GenomeFlow API — Phase 14.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class HealthResponse(BaseModel):
    status: str = Field(..., json_schema_extra={"example": "healthy"})
    app_name: str
    version: str
    timestamp_utc: str


class AnalyticsViewMetadata(BaseModel):
    view_name: str
    row_count: int
    data_path: str


class AnalyticsViewsListResponse(BaseModel):
    available_views: list[AnalyticsViewMetadata]
    total_views: int


class AnalyticsViewDataResponse(BaseModel):
    view_name: str
    row_count: int
    data: list[dict[str, Any]]


class VariantSearchItem(BaseModel):
    variant_id: str
    chromosome: str
    position: int
    reference_allele: str
    alternate_allele: str
    hgnc_symbol: str
    clinical_significance: str


class VariantSearchResponse(BaseModel):
    query_symbol: str | None = None
    query_significance: str | None = None
    total_matches: int
    variants: list[dict[str, Any]]
    provenance: dict[str, Any]


class ExpressionItem(BaseModel):
    tissue_site_detail: str
    hgnc_symbol: str
    mean_tpm: float
    median_tpm: float
    sample_count: int


class TissueExpressionResponse(BaseModel):
    query_tissue: str | None = None
    query_symbol: str | None = None
    total_records: int
    records: list[dict[str, Any]]
    provenance: dict[str, Any]


class KnowledgeQueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class KnowledgeCitation(BaseModel):
    source_id: str
    title: str
    path: str
    excerpt: str
    score: float


class KnowledgeQueryResponse(BaseModel):
    response_type: str
    answer: str
    citations: list[KnowledgeCitation]
    disclaimer: str


class SurvivalPredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_id: Literal["active", "local_multiomic"] = "active"
    model_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    age_at_diagnosis: float = Field(..., ge=0, le=120, allow_inf_nan=False, json_schema_extra={"example": 62.5}, description="Subject age in years")
    mutation_count: int = Field(default=0, ge=0, json_schema_extra={"example": 3}, description="Mutation count in the model's panel")
    somatic_mutations: list[str] = Field(
        default_factory=list,
        json_schema_extra={"example": ["TP53", "BRCA1"]},
        description="List of mutated gene symbols in panel",
    )
    gene_expression_tpm: dict[str, Annotated[float, Field(ge=0, allow_inf_nan=False)]] = Field(
        default_factory=dict,
        json_schema_extra={"example": {"TP53": 18.5, "BRCA1": 42.0}},
        description="Map of gene symbols to TPM expression values",
    )
    gene_expression_rsem: dict[str, Annotated[float, Field(ge=0, allow_inf_nan=False)]] = Field(
        default_factory=dict, description="Batch-normalized RSEM values; not TPM or z-scores")

    @field_validator("gene_expression_tpm", "gene_expression_rsem")
    @classmethod
    def canonical_genes(cls, values):
        normalized = {gene.strip().upper(): value for gene, value in values.items()}
        if len(normalized) != len(values) or "" in normalized:
            raise ValueError("Expression gene names must be non-empty and unique after normalization")
        return normalized

    @model_validator(mode="after")
    def one_expression_unit(self):
        if self.gene_expression_tpm and self.gene_expression_rsem:
            raise ValueError("Submit one expression unit; RSEM and TPM cannot be mixed")
        return self


class FeatureContribution(BaseModel):
    feature: str
    value: float


class LocalExplanation(BaseModel):
    method: str
    status: str
    implementation: str
    target_class: str
    random_seed: int
    contributions: list[FeatureContribution]
    limitations: str


class SurvivalPredictionResponse(BaseModel):
    model_id: str
    model_sha256: str
    model_label: str
    expression_unit: str | None
    promotion_status: str
    input_contract: dict[str, Any]
    predicted_status: str = Field(..., json_schema_extra={"example": "DECEASED"})
    survival_probability: float = Field(..., json_schema_extra={"example": 0.742})
    risk_score: float = Field(..., json_schema_extra={"example": 0.742})
    top_feature_attributions: list[FeatureContribution]
    local_explanations: list[LocalExplanation]
    disclaimer: str
