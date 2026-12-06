import React, { useEffect, useState } from 'react';
import { BarChart3, BookOpen, Cpu, HeartPulse, Map } from 'lucide-react';
import { api } from './api';
import SimulatorTab from './components/SimulatorTab';
import BenchmarkTab from './components/BenchmarkTab';
import UtilityTab from './components/UtilityTab';
import TheoryReportTab from './components/TheoryReportTab';

const TABS = [
  { id: 'simulator', label: 'Simulateur Tactique (M1–M5)', icon: Map },
  { id: 'benchmarks', label: 'Benchmarks (M3, M4, M7)', icon: BarChart3 },
  { id: 'utility', label: 'Priorisation U(v) (M6)', icon: HeartPulse },
  { id: 'theory', label: 'Étude Théorique & Rapport', icon: BookOpen },
];

export default function App() {
  const [activeTab, setActiveTab] = useState('simulator');
  const [seed, setSeed] = useState(12345);
  const [mode, setMode] = useState('dangerous_city');
  const [env, setEnv] = useState(null);
  const [backendOnline, setBackendOnline] = useState(false);

  useEffect(() => {
    api
      .health()
      .then(() => setBackendOnline(true))
      .catch(() => setBackendOnline(false));

    api
      .getCity(seed, mode)
      .then((data) => {
        setEnv(data);
        setBackendOnline(true);
      })
      .catch(() => setBackendOnline(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <div className="brand-mark">
              <Cpu size={20} />
            </div>
            <div>
              <div className="brand-title">
                OPERATION BLACKOUT
                <span className="badge badge-cyan">NOVA // 2045</span>
              </div>
              <div className="brand-sub">NeoCity Autonomous Rescue &amp; Pathfinding Console</div>
            </div>
          </div>

          <nav className="nav-tabs" aria-label="Navigation principale">
            {TABS.map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  className={`nav-tab ${activeTab === tab.id ? 'active' : ''}`}
                  onClick={() => setActiveTab(tab.id)}
                >
                  <Icon size={15} />
                  {tab.label}
                </button>
              );
            })}
          </nav>

          <div className="status-pill" title="Serveur HTTP Python standard (http.server)">
            <span className={`status-dot ${backendOnline ? '' : 'offline'}`} />
            <span>{backendOnline ? 'Python Core · En ligne' : 'Backend hors ligne'}</span>
          </div>
        </div>
      </header>

      <main className="main-content">
        {activeTab === 'simulator' && (
          <SimulatorTab
            seed={seed}
            setSeed={setSeed}
            mode={mode}
            setMode={setMode}
            env={env}
            setEnv={setEnv}
          />
        )}
        {activeTab === 'benchmarks' && <BenchmarkTab seed={seed} env={env} />}
        {activeTab === 'utility' && <UtilityTab seed={seed} env={env} />}
        {activeTab === 'theory' && <TheoryReportTab />}
      </main>
    </div>
  );
}
