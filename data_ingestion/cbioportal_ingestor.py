"""
cBioPortal ingestor: clinical data + mutation data for selected TCGA studies.

Source: cBioPortal public REST API (https://www.cbioportal.org/api), no auth
required. Verified against the API's documented endpoints:
  GET  /studies/{studyId}/clinical-data
  POST /genes/fetch
  POST /molecular-profiles/{molecularProfileId}/mutations/fetch

Two connectors, not one, because clinical data and mutation data are
structurally different (patient-attribute pairs vs. per-mutation records) and
the base-class contract is one fetch() -> one DataFrame -> one bronze
dataset. Splitting them keeps each bronze partition analytically coherent.

Scope decision: mutations are fetched only for a fixed driver-gene panel
(TP53, PIK3CA, BRCA1, ...), not every gene in the exome. Fetching all genes
for all patients across three studies would be a very large, slow, and
mostly-irrelevant pull for a project whose ML target is phenotype
classification from a manageable feature set - this mirrors how a real
analyst would scope a first pass, and is documented rather than silently
dropped.
"""

from __future__ import annotations

import pandas as pd
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from data_ingestion.base import BaseIngestor
from data_ingestion.config import settings

_HEADERS = {"Accept": "application/json", "Content-Type": "application/json"}
_CLINICAL_PAGE_SIZE = 100_000  # large enough that a single TCGA study never paginates


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=30))
def _get(endpoint: str, params: dict | None = None) -> object:
    url = f"{settings.cbioportal_api_base_url}/{endpoint}"
    response = requests.get(url, params=params, headers=_HEADERS, timeout=60)
    response.raise_for_status()
    return response.json()


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=30))
def _post(endpoint: str, body: object, params: dict | None = None) -> object:
    url = f"{settings.cbioportal_api_base_url}/{endpoint}"
    response = requests.post(url, json=body, params=params, headers=_HEADERS, timeout=60)
    response.raise_for_status()
    return response.json()


def _resolve_entrez_ids(gene_symbols: tuple[str, ...]) -> dict[str, int]:
    """Hugo gene symbol -> Entrez gene ID. The mutation API only accepts Entrez IDs.

    The API expects a flat array of symbol strings in the body and
    geneIdType as a query parameter -- not an array of {"hugoGeneSymbol": ...}
    objects (verified against the live API; the object-array shape returns
    a 400)."""
    gene_records = _post(
        "genes/fetch", list(gene_symbols), params={"geneIdType": "HUGO_GENE_SYMBOL"}
    )
    resolved = {g["hugoGeneSymbol"]: g["entrezGeneId"] for g in gene_records}
    missing = set(gene_symbols) - set(resolved)
    if missing:
        raise ValueError(
            f"cBioPortal did not resolve these gene symbols to Entrez IDs: {sorted(missing)}. "
            "Check for typos or renamed symbols in CBIOPORTAL_GENE_PANEL."
        )
    return resolved


class CBioPortalClinicalIngestor(BaseIngestor):
    """Patient-level clinical attributes (survival, stage, age, sex, ...) per study."""

    source_name = "cbioportal_clinical"

    def fetch(self) -> pd.DataFrame:
        frames: list[pd.DataFrame] = []
        for study_id in settings.cbioportal_study_ids:
            self.logger.info("Fetching clinical data for study=%s", study_id)
            records = _get(
                f"studies/{study_id}/clinical-data",
                params={
                    "clinicalDataType": "PATIENT",
                    "projection": "SUMMARY",
                    "pageSize": _CLINICAL_PAGE_SIZE,
                },
            )
            if not records:
                self.logger.warning("No clinical data returned for study=%s", study_id)
                continue
            df = pd.DataFrame(records)
            df["study_id"] = study_id
            frames.append(df)

        if not frames:
            return pd.DataFrame()
        return pd.concat(frames, ignore_index=True)


class CBioPortalMutationIngestor(BaseIngestor):
    """Somatic mutation records for the configured driver-gene panel, per study."""

    source_name = "cbioportal_mutation"

    def fetch(self) -> pd.DataFrame:
        entrez_by_symbol = _resolve_entrez_ids(settings.cbioportal_gene_panel)
        entrez_ids = list(entrez_by_symbol.values())
        # The mutations/fetch endpoint returns entrezGeneId only, not a symbol
        # or nested gene object (verified against the live API) -- invert the
        # map we already built to attach hugoGeneSymbol at ingestion time,
        # so bronze carries a real, consistent symbol column rather than
        # silver/gold having to guess at a response shape.
        symbol_by_entrez = {v: k for k, v in entrez_by_symbol.items()}

        frames: list[pd.DataFrame] = []
        for study_id in settings.cbioportal_study_ids:
            molecular_profile_id = f"{study_id}_mutations"
            sample_list_id = f"{study_id}_all"
            self.logger.info(
                "Fetching mutations for study=%s profile=%s genes=%s",
                study_id, molecular_profile_id, list(entrez_by_symbol),
            )
            try:
                records = _post(
                    f"molecular-profiles/{molecular_profile_id}/mutations/fetch",
                    {"entrezGeneIds": entrez_ids, "sampleListId": sample_list_id},
                )
            except requests.HTTPError as exc:
                # Not every study necessarily exposes a mutation profile under this
                # naming convention — log and continue rather than failing the whole run.
                self.logger.warning(
                    "Mutation fetch failed for study=%s (%s) — skipping this study", study_id, exc
                )
                continue

            if not records:
                self.logger.warning("No mutation records returned for study=%s", study_id)
                continue
            df = pd.DataFrame(records)
            df["study_id"] = study_id
            df["hugoGeneSymbol"] = df["entrezGeneId"].map(symbol_by_entrez)
            frames.append(df)

        if not frames:
            return pd.DataFrame()
        return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    clinical_path = CBioPortalClinicalIngestor().run()
    print(f"Done. Clinical bronze file written to: {clinical_path}")

    mutation_path = CBioPortalMutationIngestor().run()
    print(f"Done. Mutation bronze file written to: {mutation_path}")
