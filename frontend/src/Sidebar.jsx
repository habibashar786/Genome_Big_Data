import { useEffect, useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard, Dna, BarChart3, BrainCircuit, ChartNoAxesCombined,
  Workflow, FlaskConical, BookOpenText, Compass, Database, Microscope, Network, Activity,
} from 'lucide-react';
import { useMotionPreferences } from './v2/motionContext';
import { checkApiHealth, fetchPlatformStatus } from './apiClient';

const V2_UI_ENABLED = import.meta.env.VITE_V2_UI_ENABLED !== 'false';

const V2_NAV = [
  { to: '/results', icon: ChartNoAxesCombined, label: 'Results & readiness' },
  { to: '/', icon: Compass, label: 'Discover' },
  { to: '/data', icon: Database, label: 'Data Atlas' },
  { to: '/targets', icon: Microscope, label: 'Targets' },
  { to: '/findings', icon: Network, label: 'Findings' },
  { to: '/literature', icon: BookOpenText, label: 'Literature' },
  { to: '/models', icon: BrainCircuit, label: 'Models' },
  { to: '/operations', icon: Activity, label: 'Operations' },
];

const LEGACY_NAV = [
  { to: '/',          icon: LayoutDashboard, label: 'Overview' },
  { to: '/variants',  icon: Dna,             label: 'Variant Explorer' },
  { to: '/expression',icon: BarChart3,        label: 'Expression'       },
  { to: '/predict',   icon: BrainCircuit,    label: 'ML Prediction'    },
  { to: '/evaluation',icon: ChartNoAxesCombined, label: 'ML Evaluation' },
  { to: '/knowledge', icon: BookOpenText,      label: 'Knowledge Evidence' },
  { to: '/pipeline',  icon: Workflow,        label: 'Pipeline Status'  },
  { to: '/about',     icon: FlaskConical,    label: 'About'            },
];

const NAV = V2_UI_ENABLED ? V2_NAV : LEGACY_NAV;

export default function Sidebar() {
  const { mode, setMode } = useMotionPreferences();
  const [platform, setPlatform] = useState({ state: 'loading' });

  useEffect(() => {
    let active = true;
    async function loadStatus() {
      try {
        const [health, status] = await Promise.all([checkApiHealth(), fetchPlatformStatus()]);
        if (!active) return;
        setPlatform({ state: health.online ? status.status : 'unavailable', healthy: status.healthy_services, total: status.total_services, version: health.data?.version });
      } catch {
        if (active) setPlatform({ state: 'unavailable' });
      }
    }
    loadStatus();
    const interval = window.setInterval(loadStatus, 30000);
    return () => { active = false; window.clearInterval(interval); };
  }, []);

  const healthy = platform.state === 'healthy';
  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <div className="logo-mark">
          <div className="logo-icon">🧬</div>
          <div className="logo-text">
            <h2>GenomeFlow</h2>
            <span>Big Data Platform</span>
          </div>
        </div>
      </div>

      <nav className="sidebar-nav" aria-label="Primary navigation">
        <div className="nav-section-label">Navigation</div>
        {NAV.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
          >
            <Icon size={16} className="nav-icon" />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer">
        {V2_UI_ENABLED && <label className="motion-control">
          <span>Motion</span>
          <select value={mode} onChange={(event) => setMode(event.target.value)} aria-label="Motion preference">
            <option value="full">Full</option>
            <option value="reduced">Reduced</option>
            <option value="focus">Focus</option>
            <option value="static">Static</option>
          </select>
        </label>}
        <div className="sidebar-badge" aria-live="polite">
          <div className={`badge-status ${healthy ? '' : 'status-not-healthy'}`}>
            <span className={`status-dot ${healthy ? '' : 'status-dot-muted'}`} />
            {platform.state === 'loading' ? 'Checking platform' : healthy ? 'Platform healthy' : platform.state === 'degraded' ? 'Platform degraded' : 'Status unavailable'}
          </div>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>
            {platform.total ? `${platform.healthy}/${platform.total} services` : 'Live status not resolved'}{platform.version ? ` · API v${platform.version}` : ''}
          </div>
        </div>
      </div>
    </aside>
  );
}
