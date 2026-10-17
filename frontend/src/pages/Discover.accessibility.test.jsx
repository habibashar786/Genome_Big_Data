// @vitest-environment jsdom
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest';
import { cleanup, render } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, useLocation } from 'react-router-dom';
import axe from 'axe-core';
import Discover from './Discover';
import { MotionPreferencesProvider } from '../v2/MotionPreferences';

function LocationProbe() {
  const location = useLocation();
  return <output aria-label="Current route">{location.pathname}{location.search}</output>;
}

beforeAll(() => {
  window.matchMedia = vi.fn().mockImplementation(() => ({
    matches: false,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  }));
});

afterEach(cleanup);

describe('Discover accessibility', () => {
  it('has no automatically detectable WCAG A/AA violations', async () => {
    render(<MemoryRouter><MotionPreferencesProvider><Discover /></MotionPreferencesProvider></MemoryRouter>);
    const results = await axe.run(document.body, {
      runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] },
      rules: { 'color-contrast': { enabled: false } },
    });
    expect(results.violations).toEqual([]);
  });

  it('supports a keyboard-only gene-search handoff', async () => {
    const user = userEvent.setup();
    const view = render(
      <MemoryRouter>
        <MotionPreferencesProvider><Discover /><LocationProbe /></MotionPreferencesProvider>
      </MemoryRouter>,
    );
    await user.tab();
    expect(document.activeElement).toBe(view.getByLabelText('Search gene or target'));
    await user.keyboard('BRCA1');
    await user.tab();
    expect(document.activeElement).toBe(view.getByRole('button', { name: 'Explore evidence' }));
    await user.keyboard('{Enter}');
    expect(view.getByLabelText('Current route').textContent).toBe('/variants?gene=BRCA1');
  });
});
