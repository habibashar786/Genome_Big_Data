import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const css = readFileSync(new URL('../index.css', import.meta.url), 'utf8');
const token = name => css.match(new RegExp(`--${name}:\\s*(#[0-9a-f]{6})`, 'i'))[1];
const luminance = hex => {
  const channels = hex.slice(1).match(/../g).map(value => parseInt(value, 16) / 255)
    .map(value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
  return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722;
};

describe('base text contrast budget', () => {
  it('maintains AA normal-text contrast for shared text on solid application surfaces', () => {
    for (const text of ['text-primary', 'text-secondary', 'text-muted']) {
      for (const surface of ['bg-base', 'bg-surface', 'bg-card', 'bg-card-hover']) {
        const values = [luminance(token(text)), luminance(token(surface))].sort((a, b) => b - a);
        expect((values[0] + 0.05) / (values[1] + 0.05), `${text} on ${surface}`).toBeGreaterThanOrEqual(4.5);
      }
    }
  });
});
