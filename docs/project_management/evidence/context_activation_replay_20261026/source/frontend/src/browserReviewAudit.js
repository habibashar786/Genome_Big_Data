// Loaded only by vite.review.config.js, never by the production entry point.
import axe from 'axe-core';

const controls = document.createElement('aside');
controls.setAttribute('aria-label', 'Browser validation controls');
controls.style.cssText = 'margin:24px 24px 100px calc(var(--sidebar-w,0px) + 24px);padding:16px;background:#fff;color:#111;border:2px solid #111;';
const button = document.createElement('button');
button.textContent = 'Run browser accessibility audit';
button.style.cssText = 'background:#fff;color:#111;border:2px solid #111;padding:12px;font-size:16px;';
const status = document.createElement('p');
status.setAttribute('role', 'status');
const scopeLabel = document.createElement('label');
scopeLabel.textContent = 'Accessibility audit scope ';
const scope = document.createElement('select');
scope.setAttribute('aria-label', 'Accessibility audit scope');
for (const [value, text] of [['page', 'Full page'], ['app', 'GenomeFlow application'], ['context', 'Source context review']]) {
  const option = document.createElement('option'); option.value = value; option.textContent = text; scope.append(option);
}
scopeLabel.append(scope);
const requests = document.createElement('pre'); requests.id = 'browser-review-requests'; requests.hidden = true;
const entries = [];
const originalFetch = window.fetch.bind(window);
// Review-only observation of genuine browser input; no focus is moved by this harness.
const focusTrace = [];
const replayVersion = 'activation-replay-v3';
let replaySaveTimer;
const identities = new WeakMap();
let identitySequence = 0;
function describeFocus(element) {
  if (!(element instanceof HTMLElement)) return null;
  if (!identities.has(element)) identities.set(element, ++identitySequence);
  return { node: identities.get(element), tag: element.tagName,
    name: element.getAttribute('aria-label') || element.labels?.[0]?.textContent || element.textContent?.trim().slice(0, 100) || '',
    role: element.getAttribute('role'), disabled: element.getAttribute('aria-disabled'),
    inside_review: !!element.closest('.context-review') };
}
function trace(kind, event = null) {
  focusTrace.push({ kind, ms: performance.now(), wall_time_ms: Date.now(), trusted: event?.isTrusted ?? null,
    key: event?.key, code: event?.code, repeat: event?.repeat, shift: event?.shiftKey,
    detail: event?.detail, target: describeFocus(event?.target), related: describeFocus(event?.relatedTarget),
    active: describeFocus(document.activeElement),
    document_focused: document.hasFocus(), visibility: document.visibilityState,
    busy: document.querySelector('.context-review-pagination')?.getAttribute('aria-busy') ?? null,
    status: document.querySelector('.context-review-status')?.textContent ?? '',
    result_present: !!document.querySelector('[aria-label="Source context result"]') });
  clearTimeout(replaySaveTimer);
  replaySaveTimer = setTimeout(() => {
    originalFetch('/_review/audit', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind: 'activation-replay', version: replayVersion, time_origin: performance.timeOrigin,
        url: location.href, events: focusTrace, context_requests: entries, gate_blocked: true, scientific_approval: false }) }).catch(() => {});
  }, 400);
}
document.addEventListener('focusin', event => { if (event.target.closest?.('#root')) trace('focusin', event); }, true);
document.addEventListener('focusout', event => { if (event.target.closest?.('#root')) trace('focusout', event); }, true);
document.addEventListener('keydown', event => {
  if (event.target.closest?.('#root') && ['Tab', 'Enter', ' '].includes(event.key)) trace('keydown', event);
}, true);
document.addEventListener('keyup', event => {
  if (event.target.closest?.('#root') && ['Tab', 'Enter', ' '].includes(event.key)) trace('keyup', event);
}, true);
document.addEventListener('click', event => {
  if (event.target.closest?.('#root') && event.target.closest?.('button,a')) trace('activation', event);
}, true);
window.addEventListener('focus', () => trace('window-focus'));
window.addEventListener('blur', () => trace('window-blur'));
document.addEventListener('visibilitychange', () => trace('visibility'));
document.addEventListener('submit', event => { if (event.target.closest?.('.context-review')) trace('submit', event); }, true);
let previousState = '';
new MutationObserver(() => {
  const current = JSON.stringify([document.querySelector('.context-review-status')?.textContent,
    document.querySelector('.context-review-pagination')?.getAttribute('aria-busy')]);
  if (current !== previousState) { previousState = current; trace('state'); }
}).observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['aria-busy'] });
window.fetch = async (...args) => {
  const url = new URL(typeof args[0] === 'string' ? args[0] : args[0].url, location.href);
  const record = url.pathname.startsWith('/api/v1/evidence/variant-context/');
  const started = performance.now();
  try {
    const response = await originalFetch(...args);
    if (record) {
      const entry = { url: url.href, status: response.status, started_ms: started,
        finished_ms: performance.now(), duration_ms: performance.now() - started };
      if (response.ok) {
        const data = await response.clone().json();
        Object.assign(entry, { variation_id: data.variation_id, offset: data.offset,
          relationships_returned: data.relationships?.length, gate_blocked: data.gate_blocked,
          scientific_approval: data.scientific_approval, manifest_sha256: data.snapshot?.manifest_sha256 });
      }
      entries.push(entry); requests.textContent = JSON.stringify(entries);
    }
    return response;
  } catch (error) {
    if (record) { entries.push({ url: url.href, error: error.message }); requests.textContent = JSON.stringify(entries); }
    throw error;
  }
};
const output = document.createElement('pre');
output.id = 'browser-review-audit';
output.hidden = true;
button.addEventListener('click', async () => {
  button.disabled = true; status.textContent = 'Running browser accessibility audit…';
  try {
    const target = scope.value === 'context' ? document.querySelector('[aria-label="Source context review"]')
      : scope.value === 'app' ? document.getElementById('root') : document;
    const result = await axe.run(target, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa'] } });
    output.textContent = JSON.stringify({ url: location.href, userAgent: navigator.userAgent,
      viewport: { width: innerWidth, height: innerHeight }, scope: scope.value,
      context_result: document.querySelector('[aria-label="Source context result"]')?.innerText ?? null,
      context_requests: [...entries],
      violations: result.violations, incomplete: result.incomplete,
      passes: result.passes.map(item => ({ id: item.id, nodes: item.nodes.length })),
      gate_blocked: true, scientific_approval: false });
    const saved = await originalFetch('/_review/audit', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: output.textContent });
    if (!saved.ok) throw new Error('Evidence persistence failed');
    status.textContent = `Browser accessibility audit: ${result.violations.length} violations, ${result.incomplete.length} checks needing review.`;
  } catch (error) { status.textContent = `Browser audit failed: ${error.message}`; }
  finally { button.disabled = false; }
});
controls.append(scopeLabel, button, status, output, requests);
const saveFocus = document.createElement('button');
saveFocus.textContent = 'Save activation replay evidence';
saveFocus.style.cssText = button.style.cssText;
saveFocus.addEventListener('click', async () => {
  trace('save');
  const response = await originalFetch('/_review/audit', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ kind: 'activation-replay', version: replayVersion, time_origin: performance.timeOrigin,
      url: location.href, userAgent: navigator.userAgent,
      events: focusTrace, context_requests: entries, gate_blocked: true, scientific_approval: false }) });
  status.textContent = response.ok ? 'Keyboard focus evidence saved.' : 'Keyboard focus evidence save failed.';
});
controls.append(saveFocus);
document.body.append(controls);
