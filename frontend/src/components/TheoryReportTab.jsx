import React, { useEffect, useState } from 'react';
import { BookOpen, CheckCircle2, ChevronLeft, ChevronRight, Cpu, GitBranch, Layers } from 'lucide-react';
import { api } from '../api';

export default function TheoryReportTab() {
  const [payload, setPayload] = useState(null);
  const [selectedAlgo, setSelectedAlgo] = useState('A*');
  const [graphStep, setGraphStep] = useState(0);

  useEffect(() => {
    api.getTheory().then(setPayload).catch(() => {});
  }, []);

  if (!payload) {
    return <div className="panel">Chargement de l&apos;étude théorique et du rapport...</div>;
  }

  const { theory, graph_exercise } = payload;
  const algoData = graph_exercise.results[selectedAlgo];
  const currentFrame = algoData.steps[Math.min(graphStep, algoData.steps.length - 1)];
  const exploredAtStep = new Set(currentFrame?.explored || []);

  // Arêtes sur le chemin final
  const pathEdges = new Set();
  for (let i = 0; i < algoData.path.length - 1; i += 1) {
    const u = algoData.path[i];
    const v = algoData.path[i + 1];
    pathEdges.add([u, v].sort().join('-'));
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* EXERCICE 4 INTERACTIF : GRAPHE S -> G */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">
              <GitBranch size={18} color="#38bdf8" />
              Partie I · Exercice 4 — Trace Interactive sur le Graphe S → G
            </h2>
            <p style={{ margin: '0.2rem 0 0', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
              Recherche sur graphe non orienté pondéré avec départage alphabétique et test d&apos;objectif au retrait de la frontière.
            </p>
          </div>

          <div style={{ display: 'flex', gap: '0.35rem', flexWrap: 'wrap' }}>
            {['BFS', 'DFS', 'UCS', 'Greedy', 'A*'].map((algo) => (
              <button
                key={algo}
                className={`btn btn-sm ${selectedAlgo === algo ? 'btn-primary' : ''}`}
                onClick={() => {
                  setSelectedAlgo(algo);
                  setGraphStep(0);
                }}
              >
                {algo}
              </button>
            ))}
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '1.1rem', alignItems: 'start' }}>
          {/* SVG GRAPHE */}
          <div
            style={{
              background: 'var(--bg-canvas)',
              border: '1px solid var(--border)',
              borderRadius: '10px',
              padding: '0.75rem',
            }}
          >
            <svg viewBox="0 0 560 280" style={{ width: '100%', height: 'auto', display: 'block' }}>
              {graph_exercise.edges.map((e) => {
                const n1 = graph_exercise.nodes.find((n) => n.id === e.source);
                const n2 = graph_exercise.nodes.find((n) => n.id === e.target);
                const key = [e.source, e.target].sort().join('-');
                const isOnPath = pathEdges.has(key);
                const mx = (n1.x + n2.x) / 2;
                const my = (n1.y + n2.y) / 2;

                return (
                  <g key={key}>
                    <line
                      x1={n1.x}
                      y1={n1.y}
                      x2={n2.x}
                      y2={n2.y}
                      stroke={isOnPath ? '#10b981' : '#334155'}
                      strokeWidth={isOnPath ? 3.5 : 2}
                    />
                    <rect x={mx - 10} y={my - 10} width="20" height="20" rx="4" fill="#0e141d" stroke="#233044" />
                    <text
                      x={mx}
                      y={my + 4}
                      textAnchor="middle"
                      fill={isOnPath ? '#34d399' : '#cbd5e1'}
                      fontSize="11"
                      fontFamily="JetBrains Mono"
                      fontWeight="700"
                    >
                      {e.weight}
                    </text>
                  </g>
                );
              })}

              {graph_exercise.nodes.map((n) => {
                const isGoalNode = n.id === 'G';
                const isStartNode = n.id === 'S';
                const isExplored = exploredAtStep.has(n.id);
                const isRemovedNow = currentFrame?.removed?.startsWith(n.id);

                let fill = '#141c28';
                let stroke = '#475569';
                if (isStartNode) {
                  fill = '#0284c7';
                  stroke = '#7dd3fc';
                } else if (isGoalNode) {
                  fill = '#059669';
                  stroke = '#6ee7b7';
                } else if (isExplored) {
                  fill = '#1e293b';
                  stroke = '#38bdf8';
                }
                if (isRemovedNow) {
                  stroke = '#f59e0b';
                }

                return (
                  <g key={n.id}>
                    <circle
                      cx={n.x}
                      cy={n.y}
                      r={20}
                      fill={fill}
                      stroke={stroke}
                      strokeWidth={isRemovedNow ? 3.5 : 2}
                    />
                    <text
                      x={n.x}
                      y={n.y + 4}
                      textAnchor="middle"
                      fill="#ffffff"
                      fontSize="13"
                      fontFamily="Space Grotesk"
                      fontWeight="700"
                    >
                      {n.id}
                    </text>
                    <text
                      x={n.x}
                      y={n.y + 33}
                      textAnchor="middle"
                      fill="#94a3b8"
                      fontSize="10"
                      fontFamily="JetBrains Mono"
                    >
                      h={n.h}
                    </text>
                  </g>
                );
              })}
            </svg>

            {/* STEP CONTROLS */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '0.5rem', gap: '0.5rem' }}>
              <button
                className="btn btn-sm"
                onClick={() => setGraphStep((s) => Math.max(0, s - 1))}
                disabled={graphStep === 0}
              >
                <ChevronLeft size={14} /> Précédent
              </button>
              <span className="mono" style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
                Étape {graphStep + 1} / {algoData.steps.length}
              </span>
              <button
                className="btn btn-sm btn-primary"
                onClick={() => setGraphStep((s) => Math.min(algoData.steps.length - 1, s + 1))}
                disabled={graphStep >= algoData.steps.length - 1}
              >
                Suivant <ChevronRight size={14} />
              </button>
            </div>
          </div>

          {/* DÉTAIL DE LA TRACE */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            <div
              style={{
                background: 'var(--bg-canvas)',
                border: '1px solid var(--border)',
                borderRadius: '10px',
                padding: '0.85rem',
              }}
            >
              <div className="field-label">Étape active ({selectedAlgo})</div>
              <div style={{ fontSize: '0.84rem', marginBottom: '0.45rem' }}>
                Retiré de la frontière : <strong className="mono" style={{ color: '#fbbf24' }}>{currentFrame?.removed}</strong>
              </div>
              <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginBottom: '0.45rem' }}>
                {currentFrame?.note}
              </div>
              <div style={{ fontSize: '0.78rem' }}>
                <span style={{ color: 'var(--text-muted)' }}>Frontière après : </span>
                <span className="mono" style={{ color: '#38bdf8' }}>
                  [{currentFrame?.frontier_after?.join(', ') || 'vide'}]
                </span>
              </div>
            </div>

            {/* RÉCAPITULATIF DES 5 ALGORITHMES */}
            <table className="data-table">
              <thead>
                <tr>
                  <th>Algo</th>
                  <th>Exploration</th>
                  <th>Chemin</th>
                  <th>Coût</th>
                </tr>
              </thead>
              <tbody>
                {['BFS', 'DFS', 'UCS', 'Greedy', 'A*'].map((algo) => {
                  const r = graph_exercise.results[algo];
                  return (
                    <tr
                      key={algo}
                      onClick={() => {
                        setSelectedAlgo(algo);
                        setGraphStep(0);
                      }}
                      style={{ cursor: 'pointer', background: selectedAlgo === algo ? 'rgba(14,165,233,0.08)' : undefined }}
                    >
                      <td className="mono" style={{ fontWeight: 700 }}>{algo}</td>
                      <td className="mono" style={{ fontSize: '0.76rem' }}>{r.explored_order.join(' → ')}</td>
                      <td className="mono" style={{ fontSize: '0.76rem', color: '#34d399' }}>{r.path.join(' → ')}</td>
                      <td className="mono" style={{ fontWeight: 700 }}>{r.cost}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* ADMISSIBILITÉ & COHÉRENCE */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1rem', marginTop: '1rem' }}>
          <div style={{ background: 'var(--bg-canvas)', border: '1px solid var(--border)', borderRadius: '8px', padding: '0.85rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', marginBottom: '0.5rem', fontWeight: 600, fontSize: '0.85rem' }}>
              <CheckCircle2 size={16} color="#10b981" />
              Admissibilité : h(n) ≤ h*(n) — Vérifiée ({graph_exercise.heuristic_analysis.admissible ? 'OUI' : 'NON'})
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem' }}>
              {graph_exercise.heuristic_analysis.admissibility_checks.map((c) => (
                <span key={c.node} className="badge badge-emerald">
                  {c.node}: {c.h} ≤ {c.h_star}
                </span>
              ))}
            </div>
          </div>

          <div style={{ background: 'var(--bg-canvas)', border: '1px solid var(--border)', borderRadius: '8px', padding: '0.85rem' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', marginBottom: '0.5rem', fontWeight: 600, fontSize: '0.85rem' }}>
              <CheckCircle2 size={16} color="#10b981" />
              Cohérence : h(u) ≤ c(u,v) + h(v) — Vérifiée ({graph_exercise.heuristic_analysis.consistent ? 'OUI' : 'NON'})
            </div>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
              Toutes les {graph_exercise.heuristic_analysis.consistency_checks.length} arêtes orientées satisfont l&apos;inégalité triangulaire (ex. B→D : 4 ≤ 1+3, E→G : 2 ≤ 2+0). A* garantit donc l&apos;optimalité en recherche sur graphe dès la première expansion de G.
            </div>
          </div>
        </div>
      </div>

      {/* RAPPORT COMPLET : PARTIE I (EXERCICES 1-3) + PARTIE II */}
      <div className="panel">
        <div className="panel-header">
          <h2 className="panel-title">
            <BookOpen size={18} color="#10b981" />
            Rapport Explicatif Complet — Operation Blackout
          </h2>
          <span className="badge badge-slate">Partie I & Partie II</span>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(420px, 1fr))', gap: '1rem' }}>
          {/* EX 1 : PEAS */}
          <div style={{ background: 'var(--bg-canvas)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1rem' }}>
            <h3 style={{ margin: '0 0 0.65rem', fontSize: '0.95rem', color: '#38bdf8' }}>
              {theory.exercice_1.title}
            </h3>
            <table className="data-table" style={{ marginBottom: '0.75rem' }}>
              <thead>
                <tr>
                  <th>PEAS</th>
                  <th>Description</th>
                </tr>
              </thead>
              <tbody>
                {theory.exercice_1.peas.map((row) => (
                  <tr key={row.component}>
                    <td style={{ fontWeight: 600, whiteSpace: 'nowrap' }}>{row.component}</td>
                    <td style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{row.description}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div style={{ fontSize: '0.81rem', color: 'var(--text-secondary)' }}>
              <strong style={{ color: 'var(--text-primary)' }}>Architecture retenue :</strong> {theory.exercice_1.architecture.choice} — {theory.exercice_1.architecture.justification}
            </div>
          </div>

          {/* EX 2 : ENVIRONNEMENT */}
          <div style={{ background: 'var(--bg-canvas)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1rem' }}>
            <h3 style={{ margin: '0 0 0.65rem', fontSize: '0.95rem', color: '#38bdf8' }}>
              {theory.exercice_2.title}
            </h3>
            <table className="data-table" style={{ marginBottom: '0.75rem' }}>
              <thead>
                <tr>
                  <th>Propriété</th>
                  <th>Caractéristique</th>
                </tr>
              </thead>
              <tbody>
                {theory.exercice_2.table.map((row) => (
                  <tr key={row.property}>
                    <td style={{ fontWeight: 600 }}>{row.property}</td>
                    <td style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                      <div style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{row.characteristic}</div>
                      {row.justification}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
              <strong style={{ color: 'var(--text-primary)' }}>Impact d&apos;un imprévu :</strong> {theory.exercice_2.unexpected_impact}
            </div>
          </div>
        </div>

        {/* EX 3 & COMPLEXITÉS */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(420px, 1fr))', gap: '1rem', marginTop: '1rem' }}>
          <div style={{ background: 'var(--bg-canvas)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1rem' }}>
            <h3 style={{ margin: '0 0 0.65rem', fontSize: '0.95rem', color: '#38bdf8' }}>
              {theory.exercice_3.title}
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.45rem', marginBottom: '0.85rem' }}>
              {theory.exercice_3.formalization.map((f) => (
                <div key={f.component} style={{ fontSize: '0.8rem' }}>
                  <strong style={{ color: '#34d399' }}>{f.component} :</strong>{' '}
                  <span style={{ color: 'var(--text-secondary)' }}>{f.description}</span>
                </div>
              ))}
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
              {theory.exercice_3.questions.map((item) => (
                <div key={item.q} style={{ fontSize: '0.79rem', borderTop: '1px solid var(--border)', paddingTop: '0.45rem' }}>
                  <div style={{ fontWeight: 600 }}>{item.q}</div>
                  <div style={{ color: 'var(--text-secondary)' }}>{item.a}</div>
                </div>
              ))}
            </div>
          </div>

          <div style={{ background: 'var(--bg-canvas)', border: '1px solid var(--border)', borderRadius: '10px', padding: '1rem' }}>
            <h3 style={{ margin: '0 0 0.65rem', fontSize: '0.95rem', color: '#38bdf8', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <Cpu size={16} />
              Synthèse Complexités & Architecture Python (Partie II)
            </h3>
            <table className="data-table" style={{ marginBottom: '0.85rem' }}>
              <thead>
                <tr>
                  <th>Algo</th>
                  <th>Complétude</th>
                  <th>Optimalité</th>
                  <th>Temps / Espace</th>
                </tr>
              </thead>
              <tbody>
                {theory.exercice_4_complexity.map((c) => (
                  <tr key={c.algorithm}>
                    <td className="mono" style={{ fontWeight: 700 }}>{c.algorithm}</td>
                    <td style={{ fontSize: '0.77rem' }}>{c.completeness}</td>
                    <td style={{ fontSize: '0.77rem' }}>{c.optimality}</td>
                    <td className="mono" style={{ fontSize: '0.74rem' }}>{c.time} / {c.space}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
              <div style={{ fontWeight: 600, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                <Layers size={14} color="#10b981" /> Résumé des 7 Missions implémentées en Python pur :
              </div>
              <div><strong>Mission 1 & 2 :</strong> Génération 10×10 par seed étudiant, vérification BFS d&apos;accessibilité, rendu Matplotlib (`display_city`), fonctions `get_neighbors`, `is_valid`, `get_cost`, `is_goal`, `move_robot`.</div>
              <div><strong>Mission 3 :</strong> Implémentation unifiée BFS, DFS, UCS, Greedy, A* + heuristiques Manhattan & Euclidienne.</div>
              <div><strong>Mission 4 :</strong> Extension d&apos;état S=(x,y,E) avec élagage de Pareto et recharge automatique à 100 sur stations R.</div>
              <div><strong>Mission 5 :</strong> Générateur d&apos;événements (effondrement, inondation, panne -20E, nouvelle victime) et replanification dynamique.</div>
              <div><strong>Mission 6 :</strong> Arbitrage par utilité U(v) intégrant priorité quadratique, coût et énergie restante.</div>
              <div><strong>Mission 7 :</strong> Banc d&apos;essai automatique sur 4 scénarios et comparaison globale.</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
