import React, { useEffect, useState } from 'react';
import { Activity, ArrowRight, HeartPulse, Scale, Sliders } from 'lucide-react';
import { api } from '../api';

export default function UtilityTab({ seed, env }) {
  const [energy, setEnergy] = useState(100);
  const [alpha, setAlpha] = useState(0.25);
  const [beta, setBeta] = useState(10);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);

  const runCompare = async () => {
    setLoading(true);
    try {
      const res = await api.compareUtility({
        env,
        seed,
        available_energy: energy,
        alpha,
        beta,
      });
      setData(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runCompare();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [seed, energy, alpha, beta]);

  const pdf = data?.pdf_scenario;
  const simUtil = data?.city_simulation?.utility;
  const simNear = data?.city_simulation?.nearest;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* FORMULE & PARAMÈTRES */}
      <div className="panel">
        <div className="panel-header">
          <h2 className="panel-title">
            <HeartPulse size={18} color="#ef4444" />
            Mission 6 — Who Should NOVA Save First ? (Fonction d&apos;utilité)
          </h2>
          <span className="badge badge-crimson">Arbitrage Priorité · Coût · Énergie</span>
        </div>

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
            gap: '1rem',
            alignItems: 'center',
          }}
        >
          <div
            style={{
              background: 'var(--bg-canvas)',
              border: '1px solid var(--border)',
              borderRadius: '10px',
              padding: '0.9rem 1rem',
            }}
          >
            <div className="field-label">Modèle mathématique retenu</div>
            <div className="mono" style={{ fontSize: '0.88rem', color: '#38bdf8', marginBottom: '0.5rem' }}>
              U(v) = (100 · Pᵥ²) / (1 + α · Cᵥ) + β · (E_restant / 100)
            </div>
            <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
              Le terme quadratique <strong>Pᵥ²</strong> (Critique=3, Moyenne=2, Faible=1) donne un poids fort à l&apos;urgence vitale tout en pénalisant les trajets coûteux via <strong>α·Cᵥ</strong> et en valorisant la marge de sécurité énergétique <strong>E_restant</strong>. Si le trajet est énergétiquement infaisable, <strong>U(v) = -∞</strong>.
            </p>
          </div>

          <div
            style={{
              background: 'var(--bg-canvas)',
              border: '1px solid var(--border)',
              borderRadius: '10px',
              padding: '0.9rem 1rem',
              display: 'flex',
              flexDirection: 'column',
              gap: '0.65rem',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.82rem', fontWeight: 600 }}>
              <Sliders size={14} color="#38bdf8" /> Paramètres interactifs
            </div>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.76rem' }}>
                <span>Énergie disponible Eᵥ</span>
                <span className="mono">{energy} / 100</span>
              </div>
              <input type="range" min={10} max={100} step={2} value={energy} onChange={(e) => setEnergy(Number(e.target.value))} style={{ width: '100%' }} />
            </div>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.76rem' }}>
                <span>Sensibilité coût (α)</span>
                <span className="mono">{alpha.toFixed(2)}</span>
              </div>
              <input type="range" min={0.05} max={1.5} step={0.05} value={alpha} onChange={(e) => setAlpha(Number(e.target.value))} style={{ width: '100%' }} />
            </div>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.76rem' }}>
                <span>Poids marge énergétique (β)</span>
                <span className="mono">{beta}</span>
              </div>
              <input type="range" min={0} max={40} step={2} value={beta} onChange={(e) => setBeta(Number(e.target.value))} style={{ width: '100%' }} />
            </div>
          </div>
        </div>
      </div>

      {/* TABLEAU EXACT DU SUJET (V1, V2, V3) */}
      {pdf && (
        <div className="panel">
          <div className="panel-header">
            <h3 className="panel-title">
              <Scale size={17} color="#10b981" />
              Cas du Sujet (V1, V2, V3) — Fonction d&apos;utilité vs Plus Proche
            </h3>
            {loading && <span className="badge badge-slate">Calcul...</span>}
          </div>

          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Victime</th>
                  <th>Priorité (Pᵥ)</th>
                  <th>Distance Cᵥ</th>
                  <th>Énergie req.</th>
                  <th>Faisable</th>
                  <th>Score U(v)</th>
                </tr>
              </thead>
              <tbody>
                {pdf.victims.map((v) => (
                  <tr key={v.id}>
                    <td className="mono" style={{ fontWeight: 700 }}>{v.id}</td>
                    <td>
                      <span className={`badge ${v.priority === 'Critique' ? 'badge-crimson' : v.priority === 'Moyenne' ? 'badge-amber' : 'badge-slate'}`}>
                        {v.priority} ({v.priority_weight})
                      </span>
                    </td>
                    <td className="mono">{v.distance} cellules</td>
                    <td className="mono">{v.energy_required} E</td>
                    <td>
                      <span className={`badge ${v.feasible ? 'badge-emerald' : 'badge-crimson'}`}>
                        {v.feasible ? 'Oui' : 'Insuffisant'}
                      </span>
                    </td>
                    <td className="mono" style={{ fontWeight: 700, color: v.id === pdf.utility_selected ? '#34d399' : 'var(--text-primary)' }}>
                      {v.feasible ? v.utility : '-∞'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '0.9rem', marginTop: '1rem' }}>
            <div style={{ background: 'var(--bg-canvas)', border: '1px solid rgba(16, 185, 129, 0.4)', borderRadius: '8px', padding: '0.8rem' }}>
              <div className="field-label" style={{ color: '#34d399' }}>Ordre Stratégie Utilitaire U(v)</div>
              <div className="mono" style={{ fontSize: '0.98rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                {pdf.utility_order.map((id, i) => (
                  <React.Fragment key={id}>
                    <span className="badge badge-emerald">{id}</span>
                    {i < pdf.utility_order.length - 1 && <ArrowRight size={13} />}
                  </React.Fragment>
                ))}
              </div>
              <div style={{ fontSize: '0.77rem', color: 'var(--text-secondary)', marginTop: '0.35rem' }}>
                Sauve d&apos;abord la victime critique ({pdf.utility_selected}) dès que l&apos;énergie le permet.
              </div>
            </div>

            <div style={{ background: 'var(--bg-canvas)', border: '1px solid rgba(245, 158, 11, 0.4)', borderRadius: '8px', padding: '0.8rem' }}>
              <div className="field-label" style={{ color: '#fbbf24' }}>Ordre Naïf (Victime la plus proche)</div>
              <div className="mono" style={{ fontSize: '0.98rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                {pdf.nearest_order.map((id, i) => (
                  <React.Fragment key={id}>
                    <span className="badge badge-amber">{id}</span>
                    {i < pdf.nearest_order.length - 1 && <ArrowRight size={13} />}
                  </React.Fragment>
                ))}
              </div>
              <div style={{ fontSize: '0.77rem', color: 'var(--text-secondary)', marginTop: '0.35rem' }}>
                Ignore la criticité et traite V2 (Critique) en dernier.
              </div>
            </div>
          </div>
        </div>
      )}

      {/* SIMULATION COMPLÈTE SUR LA GRILLE NEOCITY */}
      {simUtil && simNear && (
        <div className="panel">
          <div className="panel-header">
            <h3 className="panel-title">
              <Activity size={17} color="#38bdf8" />
              Simulation Multi-Victimes sur NeoCity (Seed {seed})
            </h3>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '1rem' }}>
            {[
              { title: 'Stratégie Utilitaire U(v)', sim: simUtil, accent: '#10b981' },
              { title: 'Stratégie Plus Proche (Baseline)', sim: simNear, accent: '#f59e0b' },
            ].map(({ title, sim, accent }) => (
              <div
                key={title}
                style={{
                  background: 'var(--bg-canvas)',
                  border: '1px solid var(--border)',
                  borderRadius: '10px',
                  padding: '0.9rem',
                }}
              >
                <div style={{ fontWeight: 700, color: accent, marginBottom: '0.65rem' }}>{title}</div>
                <div className="kpi-grid" style={{ marginBottom: '0.75rem' }}>
                  <div className="kpi-card">
                    <div className="kpi-label">Coût Total Sauvetage</div>
                    <div className="kpi-value">{sim.total_rescue_cost}</div>
                  </div>
                  <div className="kpi-card">
                    <div className="kpi-label">Retard Pondéré (Σ P·C)</div>
                    <div className="kpi-value" style={{ color: accent }}>{sim.weighted_priority_delay}</div>
                  </div>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.45rem' }}>
                  {sim.rescue_order.map((step, i) => (
                    <div
                      key={step.victim_id}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        padding: '0.45rem 0.65rem',
                        borderRadius: '6px',
                        background: 'var(--bg-panel)',
                        border: '1px solid var(--border)',
                        fontSize: '0.79rem',
                      }}
                    >
                      <span>
                        <strong className="mono">{i + 1}. {step.victim_id}</strong> ({step.priority})
                      </span>
                      <span className="mono" style={{ color: 'var(--text-secondary)' }}>
                        Coût +{step.step_cost} · E={step.remaining_energy}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
