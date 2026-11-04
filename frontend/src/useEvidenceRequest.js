import { useEffect, useState } from 'react';

// Associate each result with its request: changing filters hides prior evidence
// immediately, and cleanup prevents older responses replacing newer results.
export function useEvidenceRequest(key, request) {
  const [result, setResult] = useState({ key, loading: true });
  if (result.key !== key) setResult({ key, loading: true });
  useEffect(() => {
    let active = true;
    Promise.resolve().then(request).then(data => {
      if (active) setResult({ key, data });
    }).catch(error => {
      if (active) setResult({ key, error: error.message || 'Evidence unavailable' });
    });
    return () => { active = false; };
  }, [key, request]);
  return result.key === key ? { loading: false, ...result } : { loading: true };
}
