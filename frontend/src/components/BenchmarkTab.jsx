import React, { useEffect, useState } from 'react';
import { BarChart3, BatteryCharging, Play, ShieldCheck, Swords } from 'lucide-react';
import { api } from '../api';

function MiniBar({ value, max, color }) {
  const pct = max > 0 ? Math.min(100, Math.round((value / max) * 100)) : 0;
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
      <div
        style={{
          flex: 1,
          height: 8,
          borderRadius: 999,
          background: 'var(--bg-canvas)',
          border: '1px solid var(--border)',
          overflow: 'hidden',
        }}
      >
        <div style={{ width: `${pct}%`, height: '100%', background: color }} />
      </div>
      <span className="mono" style={{ fontSize: '0.78rem', minWidth: 34, textAlign: 'right' }}>
        {value}
      </span>
    </div>
  );
}

export default function BenchmarkTab({ seed, env }) {
  const [battleData, setBattleData] = useState(null);
  const [finalSim, setFinalSim] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const runAllBenchmarks = async () => {
    setLoading(true);
    setError('');
    try {
      const [bRes, fRes] = await Promise.all([
        api.runBattle({ env, seed, initial_energy: 100 }),
        api.getFinalSimulation(seed),
      ]);
      setBattleData(bRes);
      setFinalSim(fRes);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runAllBenchmarks();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [seed]);

  const battleResults = battleData?.battle?.results || [];
  const maxCost = Math.max(1, ...battleResults.map((r) => r.total_cost || 0));
  const maxExplored = Math.max(1, ...battleResults.map((r) => r.explored_count || 0));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* HEADER */}
      <div className="panel" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h2 className="panel-title">
            <Swords size={18} color="#38bdf8" />
            Missions 3, 4 & 7 — Search Battle & Simulation Finale
          </h2>
          <p style={{ margin: '0.25rem 0 0', fontSize: '0.83rem', color: 'var(--text-secondary)' }}>
            Comparaison complète des 5 algorithmes (BFS, DFS, UCS, Greedy, A*), des heuristiques Manhattan vs Euclidienne, de la contrainte énergétique S=(x,y,E) et des 4 scénarios.
          </p>
        </div>
        <button className="btn btn-primary" onClick={runAllBenchmarks} disabled={loading}>
          <Play size={14} /> {loading ? 'Calcul en cours...' : `Relancer Benchmark (Seed ${seed})`}
        </button>
      </div>

      {error && <div className="panel" style={{ color: '#fca5a5' }}>{error}</div>}

      {/* MISSION 3 : SEARCH BATTLE */}
      <div className="panel">
        <div className="panel-header">
          <h3 className="panel-title">
            <BarChart3 size={17} color="#10b981" />
            Mission 3 — The Search Battle (Énergie illimitée, cible V1)
          </h3>
          <span className="badge badge-emerald">Manhattan vs Euclidienne</span>
        </div>

        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Algorithme</th>
                <th>Heuristique</th>
                <th>Coût total</th>
                <th>Étapes</th>
                <th>États explorés</th>
                <th>Temps (ms)</th>
              </tr>
            </thead>
            <tbody>
              {battleResults.map((r, idx) => (
                <tr key={idx}>
                  <td className="mono" style={{ fontWeight: 700 }}>{r.algorithm}</td>
                  <td>
                    {r.heuristic ? (
                      <span className="badge badge-cyan">{r.heuristic}</span>
                    ) : (
                      <span style={{ color: 'var(--text-muted)' }}>Non informée</span>
                    )}
                  </td>
                  <td style={{ minWidth: 160 }}>
                    <MiniBar value={r.total_cost || 0} max={maxCost} color="#10b981" />
                  </td>
                  <td className="mono">{r.steps}</td>
                  <td style={{ minWidth: 160 }}>
                    <MiniBar value={r.explored_count} max={maxExplored} color="#0ea5e9" />
                  </td>
                  <td className="mono">{r.execution_time_ms}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* MISSION 4 : ENERGY VS UNLIMITED */}
      {battleData?.energy_comparison && (
        <div className="panel">
          <div className="panel-header">
            <h3 className="panel-title">
              <BatteryCharging size={17} color="#14b8a6" />
              Mission 4 — Impact de la Contrainte Énergétique S = (x, y, E)
            </h3>
            <span className="badge badge-cyan">Batterie initiale : 100</span>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1rem' }}>
            {battleData.energy_comparison.comparisons.map((cmp) => (
              <div
                key={cmp.algorithm}
                style={{
                  background: 'var(--bg-canvas)',
                  border: '1px solid var(--border)',
                  borderRadius: '10px',
                  padding: '0.9rem',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.7rem' }}>
                  <span className="mono" style={{ fontWeight: 700, fontSize: '0.95rem' }}>{cmp.algorithm}</span>
                  <span className="badge badge-emerald">
                    {cmp.energy_constrained.found ? 'Trajet réalisable' : 'Échec'}
                  </span>
                </div>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Mode</th>
                      <th>Coût</th>
                      <th>Explorés</th>
                      <th>E restante</th>
                      <th>Recharges</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>Sans contrainte</td>
                      <td className="mono">{cmp.unlimited.total_cost}</td>
                      <td className="mono">{cmp.unlimited.explored_count}</td>
                      <td className="mono">∞</td>
                      <td className="mono">0</td>
                    </tr>
                    <tr>
                      <td>Avec S=(x,y,E)</td>
                      <td className="mono">{cmp.energy_constrained.total_cost ?? '—'}</td>
                      <td className="mono">{cmp.energy_constrained.explored_count}</td>
                      <td className="mono" style={{ color: '#34d399' }}>
                        {cmp.energy_constrained.remaining_energy}
                      </td>
                      <td className="mono">{cmp.energy_constrained.recharges_used?.length || 0}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* MISSION 7 : 4 SCENARIOS */}
      {finalSim && (
        <div className="panel">
          <div className="panel-header">
            <h3 className="panel-title">
              <ShieldCheck size={17} color="#f59e0b" />
              Mission 7 — Tableau Comparatif des 4 Scénarios
            </h3>
            <span className="badge badge-amber">3 Victimes + Retour Hôpital</span>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(520px, 1fr))', gap: '1rem' }}>
            {finalSim.scenarios.map((sc) => (
              <div
                key={sc.mode}
                style={{
                  background: 'var(--bg-canvas)',
                  border: '1px solid var(--border)',
                  borderRadius: '10px',
                  padding: '0.9rem',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.55rem' }}>
                  <div>
                    <div style={{ fontWeight: 700, fontSize: '0.92rem' }}>{sc.name}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>{sc.conditions}</div>
                  </div>
                  <span className={`badge ${sc.energy_limit ? 'badge-amber' : 'badge-slate'}`}>
                    {sc.energy_limit ? 'Énergie 100' : 'Illimitée'}
                  </span>
                </div>

                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Algo</th>
                      <th>Coût</th>
                      <th>Explorés</th>
                      <th>Temps</th>
                      <th>Énergie</th>
                      <th>Objectifs</th>
                    </tr>
                  </thead>
                  <tbody>
                    {sc.results.map((row) => (
                      <tr key={row.algorithm} style={{ opacity: row.applicable ? 1 : 0.65 }}>
                        <td className="mono" style={{ fontWeight: 600 }}>
                          {row.algorithm}
                          {!row.applicable && (
                            <span title={row.note} style={{ color: '#fbbf24', marginLeft: 4 }}>*</span>
                          )}
                        </td>
                        <td className="mono">{row.cost}</td>
                        <td className="mono">{row.explored_states}</td>
                        <td className="mono">{row.time_ms} ms</td>
                        <td className="mono">{row.energy_consumed}</td>
                        <td className="mono">
                          <span className={`badge ${row.objectives_reached === row.objectives_total ? 'badge-emerald' : 'badge-crimson'}`}>
                            {row.objectives_reached}/{row.objectives_total}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ))}
          </div>

          <div
            style={{
              marginTop: '1rem',
              padding: '0.9rem 1rem',
              borderRadius: '10px',
              background: 'var(--bg-canvas)',
              border: '1px solid var(--border)',
              fontSize: '0.84rem',
              color: 'var(--text-secondary)',
            }}
          >
            <strong style={{ color: 'var(--text-primary)' }}>Analyse & Limites (Mission 7) :</strong>{' '}
            <em>A*</em> avec contrainte énergétique S=(x,y,E) obtient le même coût optimal que <em>UCS</em> tout en explorant nettement moins d&apos;états grâce au guidage heuristique admissible (Manhattan). <em>BFS</em> minimise uniquement le nombre de cases (sous-optimal dès que les coûts terrain varient), <em>DFS</em> produit des détours très coûteux, et <em>Greedy</em> peut être piégé par des zones inondées ou obstacles.
            <br />
            <strong style={{ color: 'var(--text-primary)' }}>Pistes d&apos;amélioration :</strong>{' '}
            (1) Utiliser <em>D* Lite</em> ou <em>LPA*</em> pour réutiliser les calculs lors des replanifications dynamiques en Mission 5 ; (2) Ajouter un modèle prédictif de dégradation des routes (risque d&apos;inondation) dans la fonction de coût ; (3) Planifier conjointement le tournée multi-victimes (VRP énergétique) au lieu d&apos;une sélection gloutonne étape par étape.
          </div>
        </div>
      )}
    </div>
  );
}
