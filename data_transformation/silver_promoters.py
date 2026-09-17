"""
Concrete bronze -> silver promoters for each of the four GenomeFlow sources.

Each class declares its contract (required columns, partition scheme, dedup
key) and overrides `transform()` only where real type casting or coordinate
validation is needed. Partitioning choices here match the "Data Lake
architecture" diagram from Phase 3:
  - variant-shaped data (ClinVar) -> partitioned by chromosome, reference_build
  - reference/dimension data (Ensembl) -> partitioned by chromosome
  - study-shaped data (cBioPortal) -> partitioned by study_id
  - expression data (GTEx) -> partitioned by gtex_file_mode (dev vs. scale tier
    stay physically separate so switching modes never mixes silver data)
"""

from __future__ import annotations

import pandas as pd

from data_transformation.base_promoter import BaseSilverPromoter


class EnsemblSilverPromoter(BaseSilverPromoter):
    source_name = "ensembl"
    required_columns = (
        "ensembl_gene_id", "gene_symbol", "chromosome",
        "start_position", "end_position", "strand", "gene_biotype", "reference_build",
    )
    partition_columns = ("chromosome",)
    dedup_subset = ("ensembl_gene_id",)

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["start_position"] = pd.to_numeric(df["start_position"], errors="coerce")
        df["end_position"] = pd.to_numeric(df["end_position"], errors="coerce")
        before = len(df)
        df = df.dropna(subset=["start_position", "end_position"])
        dropped = before - len(df)
        if dropped:
            self.logger.warning("Dropped %s rows with non-numeric coordinates", dropped)
        return df


class ClinVarSilverPromoter(BaseSilverPromoter):
    source_name = "clinvar"
    required_columns = (
        "variation_id", "chromosome", "position_vcf", "ref_allele_vcf",
        "alt_allele_vcf", "reference_build", "clinical_significance",
    )
    partition_columns = ("chromosome", "reference_build")
    dedup_subset = ("variation_id",)

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["position_vcf"] = pd.to_numeric(df["position_vcf"], errors="coerce")
        before = len(df)
        # Rows without a usable VCF-normalized position/allele are structural
        # variants or other representations out of this project's declared
        # scope (Phase 2: SNP/indel via VCF coordinates only) -- drop, don't fabricate.
        df = df.dropna(subset=["position_vcf", "ref_allele_vcf", "alt_allele_vcf"])
        dropped = before - len(df)
        if dropped:
            self.logger.info(
                "Dropped %s rows without VCF-normalized coordinates (out of scope: "
                "likely structural variants)", dropped,
            )
        return df


class CBioPortalClinicalSilverPromoter(BaseSilverPromoter):
    source_name = "cbioportal_clinical"
    required_columns = ("patientId", "clinicalAttributeId", "value", "study_id")
    partition_columns = ("study_id",)
    dedup_subset = ("patientId", "clinicalAttributeId", "study_id")


class CBioPortalMutationSilverPromoter(BaseSilverPromoter):
    source_name = "cbioportal_mutation"
    required_columns = ("patientId", "entrezGeneId", "study_id")
    partition_columns = ("study_id",)
    # A patient can legitimately have multiple distinct mutations in the same
    # gene, so dedup on the full mutation identity, not just patient+gene.
    dedup_subset = ("patientId", "entrezGeneId", "proteinChange")


class GTExSilverPromoter(BaseSilverPromoter):
    source_name = "gtex_expression"
    required_columns = ("ensembl_gene_id", "gene_symbol", "reference_build", "gtex_file_mode")
    partition_columns = ("gtex_file_mode",)
    dedup_subset = ("ensembl_gene_id",)


if __name__ == "__main__":
    promoters = [
        EnsemblSilverPromoter(),
        ClinVarSilverPromoter(),
        CBioPortalClinicalSilverPromoter(),
        CBioPortalMutationSilverPromoter(),
        GTExSilverPromoter(),
    ]
    for promoter in promoters:
        try:
            path = promoter.run()
            print(f"[{promoter.source_name}] promoted -> {path}")
        except FileNotFoundError as exc:
            print(f"[{promoter.source_name}] SKIPPED (no bronze data yet): {exc}")
