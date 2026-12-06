import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  BatteryCharging,
  Compass,
  Download,
  Eye,
  Flame,
  Image as ImageIcon,
  Pause,
  Play,
  RefreshCw,
  RotateCcw,
  ShieldAlert,
  SkipForward,
  Sparkles,
  Waves,
  ZapOff,
} from 'lucide-react';
import { api } from '../api';

const TERRAIN_CLASSES = {
  '.': 'cell-normal',
  '#': 'cell-obstacle',
  '3': 'cell-damaged',
  '!': 'cell-danger',
  '~': 'cell-flood',
  R: 'cell-recharge',
};

const PRIORITY_BADGE = {
  Critique: 'badge-crimson',
  Moyenne: 'badge-amber',
  Faible: 'badge-slate',
};

export default function SimulatorTab({ seed, setSeed, mode, setMode, env, setEnv }) {
  const [algorithm, setAlgorithm] = useState('A*');
  const [heuristic, setHeuristic] = useState('manhattan');
  const [energyConstrained, setEnergyConstrained] = useState(true);
  const [initialEnergy, setInitialEnergy] = useState(100);
  const [targetType, setTargetType] = useState('V1');

  const [searchResult, setSearchResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Playback state: 'explore' (frames) ou 'move' (déplacement NOVA sur le chemin)
  const [playbackMode, setPlaybackMode] = useState('move');
  const [stepIdx, setStepIdx] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [speedMs, setSpeedMs] = useState(260);

  // Mission 5 decision logs & current energy
  const [currentEnergy, setCurrentEnergy] = useState(100);
  const [decisionLogs, setDecisionLogs] = useState([]);

  // Matplotlib modal
  const [mplImage, setMplImage] = useState(null);
  const [mplLoading, setMplLoading] = useState(false);

  const selectedGoal = useMemo(() => {
    if (!env) return null;
    if (targetType === 'H') return env.hospital;
    const found = env.victims.find((v) => v.id === targetType);
    return found ? found.pos : env.victims[0]?.pos;
  }, [env, targetType]);

  // Lancer la planification lorsque env / params changent
  const executeSearch = async (targetEnv = env, startOverride = null, energyOverride = null) => {
    if (!targetEnv) return;
    setLoading(true);
    setError('');
    try {
      const goal =
        targetType === 'H'
          ? targetEnv.hospital
          : (targetEnv.victims.find((v) => v.id === targetType) || targetEnv.victims[0])?.pos;
      const eInit = energyOverride !== null ? energyOverride : initialEnergy;
      const res = await api.runSearch({
        env: targetEnv,
        algorithm,
        heuristic,
        energy_constrained: energyConstrained,
        initial_energy: eInit,
        start: startOverride || targetEnv.nova,
        goal,
      });
      setSearchResult(res);
      setStepIdx(0);
      setIsPlaying(false);
      if (energyOverride === null) {
        setCurrentEnergy(eInit);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (env) {
      executeSearch(env);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [env, algorithm, heuristic, energyConstrained, initialEnergy, targetType]);

  // Animation loop
  const maxStep = useMemo(() => {
    if (!searchResult) return 0;
    if (playbackMode === 'explore') {
      return Math.max(0, (searchResult.frames?.length || 1) - 1);
    }
    return Math.max(0, (searchResult.path?.length || 1) - 1);
  }, [searchResult, playbackMode]);

  useEffect(() => {
    if (!isPlaying) return;
    if (stepIdx >= maxStep) {
      setIsPlaying(false);
      return;
    }
    const timer = setTimeout(() => {
      setStepIdx((prev) => Math.min(maxStep, prev + 1));
    }, speedMs);
    return () => clearTimeout(timer);
  }, [isPlaying, stepIdx, maxStep, speedMs]);

  // Position & énergie affichées à l'étape courante
  const activeNovaPos = useMemo(() => {
    if (!env) return [0, 0];
    if (playbackMode === 'move' && searchResult?.path?.length) {
      return searchResult.path[Math.min(stepIdx, searchResult.path.length - 1)];
    }
    return env.nova;
  }, [env, searchResult, playbackMode, stepIdx]);

  const activeEnergy = useMemo(() => {
    if (!energyConstrained || !searchResult?.energy_trace?.length) {
      return currentEnergy;
    }
    if (playbackMode === 'move') {
      const item = searchResult.energy_trace[Math.min(stepIdx, searchResult.energy_trace.length - 1)];
      return item ? item.energy : currentEnergy;
    }
    return currentEnergy;
  }, [energyConstrained, searchResult, playbackMode, stepIdx, currentEnergy]);

  const { exploredSet, frontierSet, pathSet } = useMemo(() => {
    const exp = new Set();
    const frt = new Set();
    const pth = new Set();
    if (!searchResult) return { exploredSet: exp, frontierSet: frt, pathSet: pth };

    if (playbackMode === 'explore' && searchResult.frames?.length) {
      const f = searchResult.frames[Math.min(stepIdx, searchResult.frames.length - 1)];
      f.explored?.forEach(([r, c]) => exp.add(`${r},${c}`));
      f.frontier?.forEach(([r, c]) => frt.add(`${r},${c}`));
    } else {
      searchResult.explored_order?.forEach(([r, c]) => exp.add(`${r},${c}`));
    }

    searchResult.path?.forEach(([r, c]) => pth.add(`${r},${c}`));
    return { exploredSet: exp, frontierSet: frt, pathSet: pth };
  }, [searchResult, playbackMode, stepIdx]);

  const handleGenerateCity = async (newSeed = seed, newMode = mode) => {
    setIsPlaying(false);
    setLoading(true);
    setError('');
    try {
      const fresh = await api.getCity(newSeed, newMode);
      setEnv(fresh);
      setDecisionLogs([]);
      setCurrentEnergy(initialEnergy);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleResetNova = () => {
    if (!env) return;
    setIsPlaying(false);
    setStepIdx(0);
    const resetEnv = { ...env, nova: [...env.initial_nova] };
    setEnv(resetEnv);
    setCurrentEnergy(initialEnergy);
  };

  // Mission 5 : Injection d'un événement imprévu depuis la position courante
  const handleTriggerEvent = async (eventType) => {
    if (!env || !selectedGoal) return;
    setIsPlaying(false);
    setLoading(true);
    setError('');
    try {
      const currentPos = activeNovaPos;
      const remainingPath =
        playbackMode === 'move' && searchResult?.path?.length
          ? searchResult.path.slice(stepIdx)
          : searchResult?.path || [currentPos];

      const workingEnv = { ...env, nova: [...currentPos] };
      const res = await api.triggerEvent({
        env: workingEnv,
        remaining_path: remainingPath,
        goal: selectedGoal,
        current_energy: activeEnergy,
        event_type: eventType,
        algorithm,
        heuristic,
        energy_constrained: energyConstrained,
      });

      setEnv(res.env);
      setCurrentEnergy(res.energy);
      setSearchResult(res.search_result);
      setStepIdx(0);
      setDecisionLogs((prev) => [
        {
          id: Date.now(),
          ...res.decision,
        },
        ...prev,
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleOpenMatplotlib = async () => {
    if (!env) return;
    setMplLoading(true);
    try {
      const res = await api.renderMatplotlib({
        env,
        path: searchResult?.path || [],
        explored: searchResult?.explored_order || [],
        title: `NeoCity (${mode}) | ${algorithm} | Seed ${seed}`,
      });
      setMplImage(`data:image/png;base64,${res.image_base64}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setMplLoading(false);
    }
  };

  if (!env) {
    return <div className="panel">Chargement de NeoCity...</div>;
  }

  const victimMap = {};
  env.victims.forEach((v) => {
    victimMap[`${v.pos[0]},${v.pos[1]}`] = v;
  });

  const energyRatio = Math.max(0, Math.min(100, activeEnergy));
  const energyColor =
    energyRatio > 50 ? '#10b981' : energyRatio > 20 ? '#f59e0b' : '#ef4444';

  const algoSupportsEnergy = algorithm === 'UCS' || algorithm === 'A*';

  return (
    <div className="sim-layout">
      {/* COLONNE GAUCHE : PARAMÈTRES & LÉGENDE */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <div className="panel">
          <div className="panel-header">
            <h2 className="panel-title">
              <Compass size={17} color="#38bdf8" />
              Configuration Mission
            </h2>
            <span className="badge badge-cyan">10×10</span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem' }}>
            <div>
              <label className="field-label">Seed Étudiant (5 chiffres)</label>
              <div style={{ display: 'flex', gap: '0.45rem' }}>
                <input
                  type="number"
                  className="input mono"
                  value={seed}
                  onChange={(e) => setSeed(Number(e.target.value) || 0)}
                />
                <button
                  className="btn btn-primary btn-sm"
                  onClick={() => handleGenerateCity(seed, mode)}
                  title="Régénérer la carte avec ce seed"
                >
                  <RefreshCw size={14} />
                </button>
              </div>
            </div>

            <div>
              <label className="field-label">Scénario (Mission 7)</label>
              <select
                className="select"
                value={mode}
                onChange={(e) => {
                  const nextMode = e.target.value;
                  setMode(nextMode);
                  if (nextMode === 'energy_crisis' || nextMode === 'blackout') {
                    setEnergyConstrained(true);
                  } else {
                    setEnergyConstrained(false);
                  }
                  handleGenerateCity(seed, nextMode);
                }}
              >
                <option value="training">Training Mode (coûts uniformes)</option>
                <option value="dangerous_city">Dangerous City (coûts variables)</option>
                <option value="energy_crisis">Energy Crisis (batterie 100)</option>
                <option value="blackout">Blackout Mode (dynamique)</option>
              </select>
            </div>

            <div>
              <label className="field-label">Objectif cible</label>
              <select
                className="select"
                value={targetType}
                onChange={(e) => setTargetType(e.target.value)}
              >
                {env.victims.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.id} — Priorité {v.priority} ({v.pos[0]}, {v.pos[1]})
                  </option>
                ))}
                <option value="H">
                  H — Hôpital ({env.hospital[0]}, {env.hospital[1]})
                </option>
              </select>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
              <div>
                <label className="field-label">Algorithme</label>
                <select
                  className="select"
                  value={algorithm}
                  onChange={(e) => setAlgorithm(e.target.value)}
                >
                  <option value="BFS">BFS</option>
                  <option value="DFS">DFS</option>
                  <option value="UCS">UCS</option>
                  <option value="Greedy">Greedy</option>
                  <option value="A*">A*</option>
                </select>
              </div>
              <div>
                <label className="field-label">Heuristique</label>
                <select
                  className="select"
                  value={heuristic}
                  onChange={(e) => setHeuristic(e.target.value)}
                  disabled={algorithm !== 'Greedy' && algorithm !== 'A*'}
                >
                  <option value="manhattan">Manhattan</option>
                  <option value="euclidean">Euclidienne</option>
                </select>
              </div>
            </div>

            <div
              style={{
                background: 'var(--bg-canvas)',
                border: '1px solid var(--border)',
                borderRadius: '8px',
                padding: '0.65rem 0.75rem',
              }}
            >
              <label
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  fontSize: '0.82rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                }}
              >
                <span>Contrainte S = (x, y, E)</span>
                <input
                  type="checkbox"
                  checked={energyConstrained}
                  onChange={(e) => setEnergyConstrained(e.target.checked)}
                />
              </label>
              {energyConstrained && !algoSupportsEnergy && (
                <div style={{ fontSize: '0.73rem', color: '#fbbf24', marginTop: '0.35rem' }}>
                  Mission 4 adapte UCS et A* à la contrainte énergétique.
                </div>
              )}
              {energyConstrained && (
                <div style={{ marginTop: '0.55rem' }}>
                  <div
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      fontSize: '0.74rem',
                      color: 'var(--text-secondary)',
                    }}
                  >
                    <span>Énergie initiale</span>
                    <span className="mono">{initialEnergy} / 100</span>
                  </div>
                  <input
                    type="range"
                    min={20}
                    max={100}
                    step={5}
                    value={initialEnergy}
                    onChange={(e) => setInitialEnergy(Number(e.target.value))}
                    style={{ width: '100%', marginTop: '0.25rem' }}
                  />
                </div>
              )}
            </div>
          </div>
        </div>

        {/* LÉGENDE TERRAINS */}
        <div className="panel">
          <div className="panel-header" style={{ marginBottom: '0.6rem', paddingBottom: '0.5rem' }}>
            <h3 className="panel-title" style={{ fontSize: '0.88rem' }}>
              Coûts & Consommation Terrain
            </h3>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.38rem', fontSize: '0.78rem' }}>
            {[
              { sym: '.', label: 'Route normale / N / H / V', cost: '1', e: '2', cls: 'cell-normal' },
              { sym: '3', label: 'Route endommagée', cost: '3', e: '5', cls: 'cell-damaged' },
              { sym: '!', label: 'Zone dangereuse', cost: '5', e: '10', cls: 'cell-danger' },
              { sym: '~', label: 'Zone inondée', cost: '10', e: '15', cls: 'cell-flood' },
              { sym: 'R', label: 'Station recharge (→ 100)', cost: '1', e: '2', cls: 'cell-recharge' },
              { sym: '#', label: 'Obstacle inaccessible', cost: '∞', e: '—', cls: 'cell-obstacle' },
            ].map((item) => (
              <div
                key={item.sym}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: '0.5rem',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <span
                    className={`city-cell ${item.cls}`}
                    style={{ width: 22, height: 22, fontSize: '0.7rem', borderRadius: 4 }}
                  >
                    {item.sym}
                  </span>
                  <span style={{ color: 'var(--text-secondary)' }}>{item.label}</span>
                </div>
                <span className="mono" style={{ color: 'var(--text-muted)', fontSize: '0.72rem' }}>
                  C:{item.cost} · E:{item.e}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* COLONNE CENTRALE : GRILLE INTERACTIVE NEOCITY + LECTURE */}
      <div className="panel">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">
              Carte Tactique NeoCity
              <span className="badge badge-emerald">Accessible 100%</span>
            </h2>
            <div style={{ fontSize: '0.76rem', color: 'var(--text-muted)', marginTop: '0.15rem' }}>
              Position NOVA : <span className="mono">({activeNovaPos[0]}, {activeNovaPos[1]})</span> · Cible :{' '}
              <span className="mono">{targetType}</span>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap' }}>
            <button className="btn btn-sm" onClick={handleResetNova}>
              <RotateCcw size={13} /> Réinitialiser
            </button>
            <button className="btn btn-sm" onClick={handleOpenMatplotlib} disabled={mplLoading}>
              <ImageIcon size={13} /> {mplLoading ? 'Génération...' : 'Vue Matplotlib'}
            </button>
          </div>
        </div>

        {error && (
          <div
            style={{
              background: 'rgba(239, 68, 68, 0.14)',
              border: '1px solid rgba(239, 68, 68, 0.4)',
              color: '#fca5a5',
              padding: '0.6rem 0.8rem',
              borderRadius: '8px',
              marginBottom: '0.85rem',
              fontSize: '0.82rem',
            }}
          >
            {error}
          </div>
        )}

        {searchResult && !searchResult.found && (
          <div
            style={{
              background: 'rgba(239, 68, 68, 0.16)',
              border: '1px solid rgba(239, 68, 68, 0.45)',
              color: '#fecaca',
              padding: '0.65rem 0.85rem',
              borderRadius: '8px',
              marginBottom: '0.85rem',
              fontSize: '0.83rem',
              display: 'flex',
              alignItems: 'center',
              gap: '0.5rem',
            }}
          >
            <AlertTriangle size={16} />
            <span>
              Aucun trajet réalisable trouvé vers cette cible avec les contraintes actuelles (obstacles ou énergie insuffisante).
            </span>
          </div>
        )}

        {/* GRILLE 10x10 + SVG TRAJECTOIRE */}
        <div className="city-board-wrap">
          <div className="city-grid">
            {env.grid.map((row, r) =>
              row.map((cell, c) => {
                const key = `${r},${c}`;
                const isNova = activeNovaPos[0] === r && activeNovaPos[1] === c;
                const isHosp = env.hospital[0] === r && env.hospital[1] === c;
                const victim = victimMap[key];
                const isExplored = exploredSet.has(key);
                const isFrontier = frontierSet.has(key);
                const isPath = pathSet.has(key);

                let cls = `city-cell ${TERRAIN_CLASSES[cell] || 'cell-normal'}`;
                if (isExplored && !isNova && !isHosp) cls += ' cell-explored';
                if (isFrontier && !isNova && !isHosp) cls += ' cell-frontier';
                if (isPath && !isNova) cls += ' cell-path';

                let label = cell === '.' || cell === '#' ? '' : cell;
                if (isNova) {
                  cls += ' entity-nova';
                  label = 'N';
                } else if (isHosp) {
                  cls += ' entity-hospital';
                  label = 'H';
                } else if (victim) {
                  cls += ` entity-victim ${targetType === victim.id ? 'target-victim' : ''}`;
                  label = victim.id;
                }

                return (
                  <div
                    key={key}
                    className={cls}
                    title={`(${r}, ${c}) | Terrain: ${cell} | ${victim ? `Victime ${victim.id} (${victim.priority})` : isHosp ? 'Hôpital' : isNova ? 'NOVA' : ''}`}
                  >
                    <span className="cell-coord">{r},{c}</span>
                    <span>{label}</span>
                  </div>
                );
              })
            )}

            {/* Superposition SVG du chemin optimal */}
            {searchResult?.found && searchResult.path?.length >= 2 && (
              <svg
                viewBox="0 0 100 100"
                preserveAspectRatio="none"
                style={{
                  position: 'absolute',
                  inset: 0,
                  width: '100%',
                  height: '100%',
                  pointerEvents: 'none',
                  zIndex: 5,
                }}
              >
                <polyline
                  fill="none"
                  stroke="#10b981"
                  strokeWidth="1.4"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeDasharray="2.5 1.5"
                  points={searchResult.path
                    .map(([r, c]) => `${c * 10 + 5},${r * 10 + 5}`)
                    .join(' ')}
                />
              </svg>
            )}
          </div>
        </div>

        {/* CONTRÔLES D'ANIMATION */}
        <div
          style={{
            marginTop: '1rem',
            background: 'var(--bg-canvas)',
            border: '1px solid var(--border)',
            borderRadius: '10px',
            padding: '0.75rem',
            display: 'flex',
            flexDirection: 'column',
            gap: '0.65rem',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
            <div style={{ display: 'flex', gap: '0.35rem' }}>
              <button
                className={`btn btn-sm ${playbackMode === 'move' ? 'btn-primary' : ''}`}
                onClick={() => {
                  setPlaybackMode('move');
                  setStepIdx(0);
                  setIsPlaying(false);
                }}
              >
                Déplacement NOVA
              </button>
              <button
                className={`btn btn-sm ${playbackMode === 'explore' ? 'btn-primary' : ''}`}
                onClick={() => {
                  setPlaybackMode('explore');
                  setStepIdx(0);
                  setIsPlaying(false);
                }}
              >
                <Eye size={13} /> Exploration ({searchResult?.frames?.length || 0})
              </button>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
              <button
                className="btn btn-sm btn-primary"
                onClick={() => {
                  if (stepIdx >= maxStep) setStepIdx(0);
                  setIsPlaying(!isPlaying);
                }}
                disabled={maxStep === 0 || loading}
              >
                {isPlaying ? <Pause size={14} /> : <Play size={14} />}
                {isPlaying ? 'Pause' : 'Animer'}
              </button>
              <button
                className="btn btn-sm"
                onClick={() => {
                  setIsPlaying(false);
                  setStepIdx((p) => Math.min(maxStep, p + 1));
                }}
                disabled={stepIdx >= maxStep}
              >
                <SkipForward size={14} />
              </button>
              <button
                className="btn btn-sm"
                onClick={() => {
                  setIsPlaying(false);
                  setStepIdx(0);
                }}
              >
                <RotateCcw size={14} />
              </button>
              <select
                className="select"
                style={{ width: 'auto', padding: '0.3rem 0.5rem', fontSize: '0.76rem' }}
                value={speedMs}
                onChange={(e) => setSpeedMs(Number(e.target.value))}
              >
                <option value={450}>Lent</option>
                <option value={240}>Normal</option>
                <option value={90}>Rapide</option>
              </select>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <input
              type="range"
              min={0}
              max={maxStep}
              value={stepIdx}
              onChange={(e) => {
                setIsPlaying(false);
                setStepIdx(Number(e.target.value));
              }}
              style={{ flex: 1 }}
            />
            <span className="mono" style={{ fontSize: '0.76rem', color: 'var(--text-secondary)', minWidth: 68, textAlign: 'right' }}>
              {stepIdx} / {maxStep}
            </span>
          </div>
        </div>
      </div>

      {/* COLONNE DROITE : TÉLÉMÉTRIE, ÉNERGIE & ÉVÉNEMENTS IMPRÉVUS */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <div className="panel">
          <div className="panel-header" style={{ marginBottom: '0.75rem', paddingBottom: '0.55rem' }}>
            <h2 className="panel-title">Télémétrie Recherche</h2>
            <span className="badge badge-slate">
              {algorithm}
              {searchResult?.heuristic ? ` · ${searchResult.heuristic}` : ''}
            </span>
          </div>

          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-label">Coût Total</div>
              <div className="kpi-value" style={{ color: '#34d399' }}>
                {searchResult?.found ? searchResult.total_cost : '—'}
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">États Explorés</div>
              <div className="kpi-value" style={{ color: '#38bdf8' }}>
                {searchResult ? searchResult.explored_count : '—'}
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Déplacements</div>
              <div className="kpi-value">{searchResult?.found ? searchResult.steps : '—'}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Temps CPU</div>
              <div className="kpi-value" style={{ fontSize: '0.98rem' }}>
                {searchResult ? `${searchResult.execution_time_ms} ms` : '—'}
              </div>
            </div>
          </div>

          {/* ÉNERGIE LIVE */}
          <div
            style={{
              marginTop: '0.85rem',
              padding: '0.7rem',
              borderRadius: '8px',
              background: 'var(--bg-canvas)',
              border: '1px solid var(--border)',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.4rem' }}>
              <span style={{ fontSize: '0.78rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                <BatteryCharging size={15} color={energyColor} />
                Batterie NOVA
              </span>
              <span className="mono" style={{ fontSize: '0.85rem', fontWeight: 700, color: energyColor }}>
                {activeEnergy} / 100
              </span>
            </div>
            <div className="energy-bar-track">
              <div
                className="energy-bar-fill"
                style={{ width: `${energyRatio}%`, backgroundColor: energyColor }}
              />
            </div>
            {searchResult?.energy_constrained && searchResult?.found && (
              <div style={{ fontSize: '0.74rem', color: 'var(--text-secondary)', marginTop: '0.45rem', display: 'flex', justifyContent: 'space-between' }}>
                <span>Énergie consommée : <strong className="mono">{searchResult.energy_consumed}</strong></span>
                <span>Recharges : <strong className="mono">{searchResult.recharges_used?.length || 0}</strong></span>
              </div>
            )}
          </div>

          {/* LISTE DES VICTIMES */}
          <div style={{ marginTop: '0.75rem', display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
            {env.victims.map((v) => (
              <button
                key={v.id}
                className={`btn btn-sm ${targetType === v.id ? 'btn-primary' : ''}`}
                onClick={() => setTargetType(v.id)}
                style={{ flex: 1 }}
              >
                {v.id}
                <span className={`badge ${PRIORITY_BADGE[v.priority] || 'badge-slate'}`} style={{ padding: '0.05rem 0.35rem' }}>
                  {v.priority[0]}
                </span>
              </button>
            ))}
          </div>
        </div>

        {/* MISSION 5 : ÉVÉNEMENTS IMPRÉVUS */}
        <div className="panel">
          <div className="panel-header" style={{ marginBottom: '0.75rem', paddingBottom: '0.55rem' }}>
            <h2 className="panel-title">
              <ShieldAlert size={16} color="#fbbf24" />
              Mission 5 · Événements Imprévus
            </h2>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.45rem', marginBottom: '0.75rem' }}>
            <button
              className="btn btn-sm btn-danger"
              onClick={() => handleTriggerEvent('effondrement')}
              disabled={loading}
            >
              <Flame size={13} /> Effondrement
            </button>
            <button
              className="btn btn-sm"
              onClick={() => handleTriggerEvent('inondation')}
              disabled={loading}
            >
              <Waves size={13} color="#60a5fa" /> Inondation
            </button>
            <button
              className="btn btn-sm"
              onClick={() => handleTriggerEvent('panne_energetique')}
              disabled={loading}
            >
              <ZapOff size={13} color="#fbbf24" /> Panne -20E
            </button>
            <button
              className="btn btn-sm"
              onClick={() => handleTriggerEvent('nouvelle_victime')}
              disabled={loading}
            >
              <Sparkles size={13} color="#f87171" /> + Victime
            </button>
          </div>
          <button
            className="btn btn-sm btn-primary"
            style={{ width: '100%', marginBottom: '0.85rem' }}
            onClick={() => handleTriggerEvent(null)}
            disabled={loading}
          >
            Déclencher Événement Aléatoire
          </button>

          <div className="field-label">Journal des Décisions ({decisionLogs.length})</div>
          {decisionLogs.length === 0 ? (
            <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', padding: '0.5rem 0' }}>
              Aucun événement déclenché. Avancez NOVA et injectez un imprévu pour tester la replanification.
            </div>
          ) : (
            <div className="log-list">
              {decisionLogs.map((log) => (
                <div
                  key={log.id}
                  className={`log-item ${!log.feasible ? 'danger' : log.replanned ? 'warn' : 'ok'}`}
                >
                  <div style={{ fontWeight: 600, marginBottom: '0.2rem' }}>{log.event.description}</div>
                  <div style={{ color: 'var(--text-secondary)', fontSize: '0.74rem' }}>{log.action}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* MODAL MATPLOTLIB */}
      {mplImage && (
        <div
          onClick={() => setMplImage(null)}
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0,0,0,0.75)',
            zIndex: 100,
            display: 'grid',
            placeItems: 'center',
            padding: '1.5rem',
          }}
        >
          <div
            className="panel"
            onClick={(e) => e.stopPropagation()}
            style={{ maxWidth: 560, width: '100%' }}
          >
            <div className="panel-header">
              <h3 className="panel-title">Rendu Python Matplotlib (display_city)</h3>
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <a
                  href={mplImage}
                  download={`neocity_seed_${seed}.png`}
                  className="btn btn-sm btn-primary"
                  style={{ textDecoration: 'none' }}
                >
                  <Download size={13} /> PNG
                </a>
                <button className="btn btn-sm" onClick={() => setMplImage(null)}>
                  Fermer
                </button>
              </div>
            </div>
            <img
              src={mplImage}
              alt="Carte Matplotlib NeoCity"
              style={{ width: '100%', borderRadius: '8px', display: 'block' }}
            />
          </div>
        </div>
      )}
    </div>
  );
}
