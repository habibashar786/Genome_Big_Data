// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import axe from 'axe-core';
import WorkspaceHub from './WorkspaceHub';

afterEach(cleanup);
describe('V2 workspace navigation accessibility', () => {
  it.each(['/targets', '/findings', '/literature', '/models', '/operations'])('has labelled actions and structural accessibility on %s', async route => {
    const view = render(<MemoryRouter initialEntries={[route]}><WorkspaceHub /></MemoryRouter>);
    expect(view.getByRole('heading', { level: 1 })).toBeTruthy();
    for (const link of view.getAllByRole('link')) expect(link.textContent.trim()).not.toBe('');
    const results = await axe.run(document.body, {
      runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'] },
      rules: { 'color-contrast': { enabled: false } },
    });
    expect(results.violations).toEqual([]);
  });
});
