// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import Results from './Results';
import snapshot from '../../public/results/assessment.json';

afterEach(()=>{cleanup();vi.unstubAllGlobals();});
it('shows measured blocked gates and filters planned capabilities',async()=>{
  vi.stubGlobal('fetch',vi.fn().mockResolvedValue({ok:true,json:async()=>snapshot}));
  render(<MemoryRouter><Results/></MemoryRouter>);
  await screen.findByText('49,981');
  expect(screen.getByText('Failed')).toBeTruthy();
  expect(screen.getByText('Blocked')).toBeTruthy();
  expect(screen.getByText(/Overall release remains blocked/)).toBeTruthy();
  fireEvent.change(screen.getByLabelText('Show'),{target:{value:'Planned integration'}});
  expect(screen.getByText('Saved investigations')).toBeTruthy();
  expect(screen.queryByRole('heading',{name:'Variant Explorer',exact:true})).toBeNull();
});
it('reports missing evidence without substituting a pass',async()=>{
  vi.stubGlobal('fetch',vi.fn().mockResolvedValue({ok:false}));
  render(<MemoryRouter><Results/></MemoryRouter>);
  expect(await screen.findByRole('alert')).toBeTruthy();
  expect(screen.queryByText('Candidate ready')).toBeNull();
});
