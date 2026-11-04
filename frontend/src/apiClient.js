/**
 * GenomeFlow Centralized API Client — AI Engineering & API Integration Layer.
 * Provides resilient fetch wrappers, latency instrumentation, and graceful offline degradation.
 */

const API_BASE = '/api/v1';

async function requestContextReview(variationId, offset, exportAll = false) {
  const res = await fetch(`${API_BASE}/evidence/variant-context/${encodeURIComponent(variationId)}${exportAll ? "/export" : `?offset=${offset}&limit=50`}`, { signal: AbortSignal.timeout(10000) });
  if (!res.ok) {
    const error = await res.json().catch(() => ({}));
    throw new Error(typeof error.detail === 'string' ? error.detail : 'Source context review is unavailable.');
  }
  const data = await res.json();
  if (data.schema_version !== 'context-review-v1' || data.gate_blocked !== true || data.scientific_approval !== false
      || data.variation_id !== variationId || data.offset !== offset || !Array.isArray(data.relationships)
      || !Array.isArray(data.components) || !Number.isInteger(data.total_relationships) || !data.snapshot?.manifest_sha256) {
    throw new Error('Source context review contract failed validation.');
  }
  if (data.preferred_locus !== null || !data.relationships.every(row => row.effect_status === 'unassessed'
      && row.quality_credit === false && Array.isArray(row.identity_reasons)
      && row.relationship_context && typeof row.relationship_context.scope === 'string'
      && row.raw_attributes && typeof row.raw_attributes === 'object')) {
    throw new Error('Source context review contract failed validation.');
  }
  if (data.runtime_activation !== undefined && data.runtime_activation !== false) {
    throw new Error('Source context review contract failed validation.');
  }
  if (exportAll && (data.runtime_activation !== false
      || data.acceptance_states?.scientific_review !== 'pending_reviewer'
      || data.relationships.length !== data.total_relationships
      || data.limit !== data.total_relationships
      || !data.relationships.every((row, index) => row.source_ordinal === index + 1))) {
    throw new Error('Incomplete or unapproved research review export.');
  }
  return data;
}

export function fetchContextReview(variationId, offset = 0) {
  return requestContextReview(variationId, offset);
}

export function fetchContextReviewExport(variationId) {
  return requestContextReview(variationId, 0, true);
}

export async function fetchDatasetInventory() {
  const res = await fetch(`${API_BASE}/evidence/datasets`, { signal: AbortSignal.timeout(10000) });
  if (!res.ok) throw new Error(`Dataset inventory API error: ${res.status}`);
  const data = await res.json();
  if (!Array.isArray(data.datasets)) throw new Error('Invalid dataset inventory response');
  return data;
}

export async function checkApiHealth() {
  const startTime = performance.now();
  try {
    const res = await fetch('/health', { signal: AbortSignal.timeout(3000) });
    const latency = Math.round(performance.now() - startTime);
    if (!res.ok) throw new Error(`Health check failed: ${res.status}`);
    const data = await res.json();
    return { online: true, latency, data };
  } catch (err) {
    return { online: false, latency: Math.round(performance.now() - startTime), error: err.message };
  }
}

export async function predictSurvivalLive(payload) {
  const startTime = performance.now();
  try {
    const res = await fetch(`${API_BASE}/predict/survival`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(5000),
    });
    const latency = Math.round(performance.now() - startTime);
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      const detail = typeof error.detail === 'string' ? error.detail : 'Inputs do not match the selected model contract.';
      throw new Error(`${detail} (HTTP ${res.status})`);
    }
    const data = await res.json();
    return { success: true, latency, data, source: 'live_fastapi_backend' };
  } catch (err) {
    console.warn('[API Client] Live prediction unavailable; no substitute score was generated:', err.message);
    return { success: false, latency: Math.round(performance.now() - startTime), error: err.message, source: 'live_api_unavailable' };
  }
}

export async function fetchPredictionModels() {
  const res = await fetch(`${API_BASE}/predict/models`, { signal: AbortSignal.timeout(5000) });
  if (!res.ok) throw new Error(`Model contract unavailable (HTTP ${res.status})`);
  return res.json();
}

export async function fetchModelEvaluation(modelId = 'active') {
  const res = await fetch(`${API_BASE}/predict/evaluation?model_id=${encodeURIComponent(modelId)}`, { signal: AbortSignal.timeout(5000) });
  if (res.status === 404) return { available: false };
  if (!res.ok) throw new Error(`Evaluation API error: ${res.status}`);
  return { available: true, data: await res.json() };
}

export async function askPlatformKnowledge(question) {
  const res = await fetch(`${API_BASE}/knowledge/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
    signal: AbortSignal.timeout(8000),
  });
  if (!res.ok) throw new Error(`Knowledge API error: ${res.status}`);
  return res.json();
}

export async function fetchEvidenceManifest() {
  const res = await fetch(`${API_BASE}/evidence/manifest`, { signal: AbortSignal.timeout(5000) });
  if (!res.ok) throw new Error(`Evidence API error: ${res.status}`);
  return res.json();
}

export async function fetchDataQualityReport() {
  const res = await fetch(`${API_BASE}/evidence/data-quality`, { signal: AbortSignal.timeout(10000) });
  if (!res.ok) throw new Error(`Data-quality API error: ${res.status}`);
  return res.json();
}

export async function fetchGeneResolutionReview() {
  const res = await fetch(`${API_BASE}/evidence/gene-resolution-review`, { signal: AbortSignal.timeout(10000) });
  if (!res.ok) throw new Error(`Gene-resolution API error: ${res.status}`);
  return res.json();
}

export async function fetchPlatformStatus() {
  const res = await fetch(`${API_BASE}/platform/status`, { signal: AbortSignal.timeout(5000) });
  if (!res.ok) throw new Error(`Platform status API error: ${res.status}`);
  return res.json();
}

export async function searchVariantsLive(geneSymbol = '', significance = '', limit = 50) {
  try {
    const params = new URLSearchParams({ limit: String(limit) });
    if (geneSymbol) params.append('gene', geneSymbol);
    if (significance && significance !== 'All') params.append('significance', significance);

    const res = await fetch(`${API_BASE}/variants/search?${params.toString()}`, {
      signal: AbortSignal.timeout(4000),
    });
    if (!res.ok) throw new Error(`API error: ${res.status}`);
    const data = await res.json();
    return { success: true, variants: data.variants || [], total: data.total_matches || 0, provenance: data.provenance };
  } catch (err) {
    console.warn('[API Client] Live variant search failed:', err.message);
    return { success: false, error: err.message };
  }
}

export async function fetchTissueExpressionLive(gene = 'TP53') {
  try {
    const res = await fetch(`${API_BASE}/expression/tissue?gene=${encodeURIComponent(gene)}&limit=100`, {
      signal: AbortSignal.timeout(15000),
    });
    if (!res.ok) throw new Error(`API error: ${res.status}`);
    const data = await res.json();
    return { success: true, records: data.records || [], total: data.total_records || 0, provenance: data.provenance };
  } catch (err) {
    console.warn('[API Client] Live tissue expression failed:', err.message);
    return { success: false, error: err.message };
  }
}
