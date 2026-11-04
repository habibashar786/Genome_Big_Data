import { lazy, Suspense, useEffect } from 'react';
import { BrowserRouter, Routes, Route, useLocation } from 'react-router-dom';
import Sidebar from './Sidebar';

const Overview = lazy(() => import('./pages/Overview'));
const VariantExplorer = lazy(() => import('./pages/VariantExplorer'));
const Expression = lazy(() => import('./pages/Expression'));
const MLPredict = lazy(() => import('./pages/MLPredict'));
const ModelEvaluation = lazy(() => import('./pages/ModelEvaluation'));
const KnowledgeEvidence = lazy(() => import('./pages/KnowledgeEvidence'));
const Pipeline = lazy(() => import('./pages/Pipeline'));
const About = lazy(() => import('./pages/About'));
const Discover = lazy(() => import('./pages/Discover'));
const WorkspaceHub = lazy(() => import('./pages/WorkspaceHub'));
const DataAtlas = lazy(() => import('./pages/DataAtlas'));
const Results = lazy(() => import('./pages/Results'));
const EvidenceGraph = lazy(() => import('./pages/EvidenceGraph'));

const V2_UI_ENABLED = import.meta.env.VITE_V2_UI_ENABLED !== 'false';

function RouteAccessibility() {
  const { pathname } = useLocation();
  useEffect(() => {
    document.getElementById('main-content')?.focus({ preventScroll: true });
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
  }, [pathname]);
  return null;
}

export default function App() {
  return (
    <BrowserRouter>
      <RouteAccessibility />
      <div className="app-shell">
        <a className="skip-link" href="#main-content">Skip to main content</a>
        <Sidebar />
        <main id="main-content" className="main-content" tabIndex={-1}>
          <Suspense fallback={<div className="route-loading" role="status">Loading workspace…</div>}>
            <Routes>
              <Route path="/results" element={<Results />} />
              <Route path="/"           element={V2_UI_ENABLED ? <Discover /> : <Overview />} />
              <Route path="/data"       element={V2_UI_ENABLED ? <DataAtlas /> : <WorkspaceHub />} />
              <Route path="/targets"    element={<WorkspaceHub />} />
              <Route path="/findings"   element={<WorkspaceHub />} />
              <Route path="/literature" element={<WorkspaceHub />} />
              <Route path="/models"     element={<WorkspaceHub />} />
              <Route path="/operations" element={<WorkspaceHub />} />
              <Route path="/variants"   element={<VariantExplorer />} />
              <Route path="/expression" element={<Expression />} />
              <Route path="/predict"    element={<MLPredict />} />
              <Route path="/evaluation" element={<ModelEvaluation />} />
              <Route path="/knowledge"  element={<KnowledgeEvidence />} />
              <Route path="/evidence-graph" element={<EvidenceGraph />} />
              <Route path="/pipeline"   element={<Pipeline />} />
              <Route path="/about"      element={<About />} />
            </Routes>
          </Suspense>
        </main>
      </div>
    </BrowserRouter>
  );
}
