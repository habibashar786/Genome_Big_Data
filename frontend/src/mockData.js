// Shared mock data used across all dashboard pages
export const MOCK_STATS = {
  totalVariants: 12847,
  pathogenicVariants: 1203,
  genesAnalyzed: 284,
  subjects: 8532,
  testsRun: 93,
  pipelineRuns: 47,
  meanRocAuc: 0.791,
  dataLakeSizeGb: 2.4,
};

export const VARIANT_DATA = [
  { gene: 'TP53',   chr: '17', pos: 7674220,  ref: 'G', alt: 'A', significance: 'Pathogenic',            review: '4 stars', af: 0.0023 },
  { gene: 'BRCA1',  chr: '17', pos: 43092919, ref: 'A', alt: 'T', significance: 'Pathogenic',            review: '3 stars', af: 0.0011 },
  { gene: 'BRCA2',  chr: '13', pos: 32340300, ref: 'C', alt: 'T', significance: 'Likely pathogenic',     review: '2 stars', af: 0.0008 },
  { gene: 'EGFR',   chr: '7',  pos: 55174772, ref: 'T', alt: 'G', significance: 'VUS',                   review: '2 stars', af: 0.0041 },
  { gene: 'KRAS',   chr: '12', pos: 25398281, ref: 'C', alt: 'A', significance: 'Pathogenic',            review: '4 stars', af: 0.0193 },
  { gene: 'PIK3CA', chr: '3',  pos: 179234297,ref: 'G', alt: 'A', significance: 'Likely pathogenic',     review: '3 stars', af: 0.0057 },
  { gene: 'PTEN',   chr: '10', pos: 89692905, ref: 'A', alt: 'G', significance: 'Uncertain significance',review: '1 star',  af: 0.0015 },
  { gene: 'MYC',    chr: '8',  pos: 128748315,ref: 'T', alt: 'C', significance: 'Benign',                review: '2 stars', af: 0.0312 },
  { gene: 'RB1',    chr: '13', pos: 48877882, ref: 'C', alt: 'G', significance: 'Pathogenic',            review: '3 stars', af: 0.0009 },
  { gene: 'BRAF',   chr: '7',  pos: 140453136,ref: 'A', alt: 'T', significance: 'Pathogenic',            review: '4 stars', af: 0.0028 },
  { gene: 'ERBB2',  chr: '17', pos: 39709170, ref: 'G', alt: 'C', significance: 'Likely benign',         review: '2 stars', af: 0.0044 },
  { gene: 'ARID1A', chr: '1',  pos: 27098003, ref: 'T', alt: 'A', significance: 'VUS',                   review: '1 star',  af: 0.0019 },
];

export const EXPRESSION_DATA = {
  TP53: [
    { tissue: 'Breast',  tpm: 12.4 }, { tissue: 'Lung',   tpm: 9.8  },
    { tissue: 'Colon',   tpm: 11.2 }, { tissue: 'Brain',  tpm: 7.3  },
    { tissue: 'Liver',   tpm: 14.1 }, { tissue: 'Kidney', tpm: 8.6  },
    { tissue: 'Ovary',   tpm: 10.5 }, { tissue: 'Skin',   tpm: 6.9  },
  ],
  BRCA1: [
    { tissue: 'Breast',  tpm: 6.2  }, { tissue: 'Lung',   tpm: 2.1  },
    { tissue: 'Colon',   tpm: 3.4  }, { tissue: 'Brain',  tpm: 1.8  },
    { tissue: 'Liver',   tpm: 2.9  }, { tissue: 'Kidney', tpm: 3.2  },
    { tissue: 'Ovary',   tpm: 8.7  }, { tissue: 'Skin',   tpm: 1.4  },
  ],
  KRAS: [
    { tissue: 'Breast',  tpm: 18.3 }, { tissue: 'Lung',   tpm: 22.1 },
    { tissue: 'Colon',   tpm: 31.7 }, { tissue: 'Brain',  tpm: 14.2 },
    { tissue: 'Liver',   tpm: 25.4 }, { tissue: 'Kidney', tpm: 19.8 },
    { tissue: 'Ovary',   tpm: 16.9 }, { tissue: 'Skin',   tpm: 12.7 },
  ],
  EGFR: [
    { tissue: 'Breast',  tpm: 8.9  }, { tissue: 'Lung',   tpm: 34.2 },
    { tissue: 'Colon',   tpm: 11.3 }, { tissue: 'Brain',  tpm: 19.7 },
    { tissue: 'Liver',   tpm: 6.4  }, { tissue: 'Kidney', tpm: 13.1 },
    { tissue: 'Ovary',   tpm: 7.8  }, { tissue: 'Skin',   tpm: 22.5 },
  ],
  BRAF: [
    { tissue: 'Breast',  tpm: 4.1  }, { tissue: 'Lung',   tpm: 5.6  },
    { tissue: 'Colon',   tpm: 7.2  }, { tissue: 'Brain',  tpm: 9.4  },
    { tissue: 'Liver',   tpm: 3.8  }, { tissue: 'Kidney', tpm: 6.1  },
    { tissue: 'Ovary',   tpm: 4.7  }, { tissue: 'Skin',   tpm: 18.3 },
  ],
};

export const SIGNIFICANCE_DIST = [
  { name: 'Pathogenic',             count: 1203, color: '#fb7185' },
  { name: 'Likely pathogenic',      count: 743,  color: '#fbbf24' },
  { name: 'VUS',                    count: 4821, color: '#a78bfa' },
  { name: 'Likely benign',          count: 3104, color: '#38bdf8' },
  { name: 'Benign',                 count: 2976, color: '#34d399' },
];

export const PIPELINE_PHASES = [
  { name: 'Data Ingestion',   status: 'done',    duration: '2.1s',  records: '284,391' },
  { name: 'Silver Promotion', status: 'done',    duration: '3.7s',  records: '271,842' },
  { name: 'Gold Build',       status: 'done',    duration: '1.4s',  records: '8,532'   },
  { name: 'Spark Analytics',  status: 'done',    duration: '18.2s', records: '12,847'  },
  { name: 'Data Quality Gate',status: 'done',    duration: '0.3s',  records: '3 checks'},
  { name: 'Analytics Views',  status: 'done',    duration: '0.9s',  records: '8 views' },
  { name: 'ML Pipeline',      status: 'done',    duration: '57.5s', records: 'AUC 0.79'},
  { name: 'SHAP Explainability',status:'done',   duration: '1.2s',  records: '11 feats'},
];

export const FEATURE_IMPORTANCES = [
  { feature: 'age_at_diagnosis', importance: 0.218, color: '#38bdf8' },
  { feature: 'mut_TP53',         importance: 0.187, color: '#fb7185' },
  { feature: 'mutation_count',   importance: 0.164, color: '#a78bfa' },
  { feature: 'expr_KRAS',        importance: 0.121, color: '#fbbf24' },
  { feature: 'mut_KRAS',         importance: 0.098, color: '#34d399' },
  { feature: 'expr_TP53',        importance: 0.079, color: '#f97316' },
  { feature: 'mut_BRCA1',        importance: 0.067, color: '#06b6d4' },
  { feature: 'expr_EGFR',        importance: 0.066, color: '#8b5cf6' },
];
