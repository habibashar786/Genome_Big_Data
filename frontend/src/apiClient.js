/**
 * GenomeFlow Centralized API Client — AI Engineering & API Integration Layer.
 * Provides resilient fetch wrappers, latency instrumentation, and graceful offline degradation.
 */

const API_BASE = '/api/v1';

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
    if (!res.ok) throw new Error(`API error: ${res.status}`);
    const data = await res.json();
    return { success: true, latency, data, source: 'live_fastapi_backend' };
  } catch (err) {
    console.warn('[API Client] Live prediction unavailable; no substitute score was generated:', err.message);
    return { success: false, latency: Math.round(performance.now() - startTime), error: err.message, source: 'live_api_unavailable' };
  }
}

export async function fetchModelEvaluation() {
  const res = await fetch(`${API_BASE}/predict/evaluation`, { signal: AbortSignal.timeout(5000) });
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
      signal: AbortSignal.timeout(4000),
    });
    if (!res.ok) throw new Error(`API error: ${res.status}`);
    const data = await res.json();
    return { success: true, records: data.records || [], total: data.total_records || 0, provenance: data.provenance };
  } catch (err) {
    console.warn('[API Client] Live tissue expression failed:', err.message);
    return { success: false, error: err.message };
  }
}
