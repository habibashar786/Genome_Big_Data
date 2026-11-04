// Isolated headless browser; never attaches to a user's browser/profile/input.
import { createRequire } from 'node:module';
import fs from 'node:fs/promises';
import path from 'node:path';
import assert from 'node:assert/strict';
const root = process.cwd();
const require = createRequire(path.join(root, 'frontend/package.json'));
const puppeteer = require('puppeteer-core');
const out = path.join(root, '.tools/context-background-replay-20261026');
await fs.mkdir(out, { recursive: true });
const actions = [], cases = [];
const browser = await puppeteer.launch({
  executablePath: process.env.REPLAY_BROWSER || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  headless: true, args: ['--no-first-run', '--disable-extensions'],
});
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
try {
  for (const key of ['Enter', 'Space']) for (let iteration = 1; iteration <= 3; iteration++) {
    const page = await browser.newPage();
    await page.setViewport({ width: 1280, height: 900 });
    const errors = [];
    page.on('pageerror', error => { errors.push(error.message); console.log('pageerror', error.message); });
    page.on('requestfailed', request => console.log('requestfailed', request.url(), request.failure()?.errorText));
    const act = async (name, operation) => {
      const action = { case: `${key}-${iteration}`, name, started_wall_ms: Date.now() };
      await operation();
      action.finished_wall_ms = Date.now();
      action.active = await page.evaluate(() => ({ tag: document.activeElement.tagName,
        name: document.activeElement.getAttribute('aria-label') || document.activeElement.textContent?.trim().slice(0,100) || document.activeElement.labels?.[0]?.textContent }));
      actions.push(action);
    };
    await page.goto('http://127.0.0.1:5184/variants', { waitUntil: 'domcontentloaded' });
    await page.waitForSelector('.context-review input', { timeout: 60000 }).catch(async error => {
      await fs.writeFile(path.join(out, 'startup-diagnostic.json'), JSON.stringify({ errors, text: await page.evaluate(() => document.body.innerText), url: page.url() }, null, 2));
      throw error;
    });
    await act('seed VariationID', async () => {
      await page.click('.context-review input'); await page.keyboard.type('3572');
    });
    await act('Tab to submit', () => page.keyboard.press('Tab'));
    assert.equal(actions.at(-1).active.name, 'Inspect source context');
    await act('submit Enter', () => page.keyboard.press('Enter'));
    await page.waitForFunction(() => document.querySelector('.context-review-status')?.textContent.includes('1 through 50 of 137'));
    await sleep(3000);
    const held = await page.evaluate(() => document.activeElement.textContent.trim());
    assert.equal(held, 'Inspect source context', 'Unexpected post-result focus reset');
    await act('Tab to table', () => page.keyboard.press('Tab'));
    assert.equal(actions.at(-1).active.name, 'Source relationship table');
    await act('Tab to Previous', () => page.keyboard.press('Tab'));
    assert.equal(actions.at(-1).active.name, 'Previous context page');
    await act('Tab to Next', () => page.keyboard.press('Tab'));
    assert.equal(actions.at(-1).active.name, 'Next context page');
    await act(`activate Next with ${key}`, () => page.keyboard.press(key));
    await page.waitForFunction(() => document.querySelector('.context-review-pagination')?.getAttribute('aria-busy') === 'true');
    await act(`repeat ${key} while busy`, () => page.keyboard.press(key));
    await page.waitForFunction(() => document.querySelector('.context-review-status')?.textContent.includes('51 through 100 of 137'));
    await sleep(1500);
    const result = await page.evaluate(() => ({
      status: document.querySelector('.context-review-status').textContent,
      active: document.activeElement.textContent.trim(), url: location.href,
      requests: JSON.parse(document.querySelector('#browser-review-requests').textContent),
    }));
    assert.match(result.status, /Gate blocked\. Independent approval pending/);
    assert.match(result.status, /51 through 100 of 137/);
    assert.equal(result.active, 'Next context page');
    assert.equal(result.url, 'http://127.0.0.1:5184/variants');
    assert.equal(result.requests.filter(r => r.offset === 50).length, 1);
    assert.equal(result.requests.filter(r => r.offset === 100).length, 0);
    assert.ok(result.requests.every(r => r.gate_blocked && !r.scientific_approval));
    assert.deepEqual(errors, []);
    cases.push({ case: `${key}-${iteration}`, result, page_errors: errors, passed: true });
    await page.close();
  }
} finally {
  const version = await browser.version();
  await browser.close();
  await fs.writeFile(path.join(out, 'headless-replay.json'), JSON.stringify({
    mode: 'headless isolated browser; no desktop input; no native Edge/Narrator qualification',
    browser: version, cases, actions, gate_blocked: true, scientific_approval: false,
    expected_cases: 6, completed: cases.length === 6,
  }, null, 2));
}
console.log(JSON.stringify({ passed: cases.length, gate_blocked: true }));
