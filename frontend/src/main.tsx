import { useEffect, useMemo, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  DoorOpen,
  Swords,
  ShieldAlert,
  KeyRound,
  LockKeyhole,
  Skull,
  Store,
  Tent,
  Gem,
  Hammer,
  ChartColumn,
  Boxes,
  Castle,
  ChevronDown,
  Copy,
  Check,
  Dices,
  Download,
  LoaderCircle,
  Minus,
  Plus,
  Route,
  Scan,
  SlidersHorizontal,
  Sparkles,
  Waypoints,
  Workflow,
} from 'lucide-react'
import '@fontsource-variable/inter'
import '@fontsource/ibm-plex-mono/latin-500.css'
import { generate, type Settings, type Dungeon, type RoomRole } from './api'
import { Insights } from './Insights'
import { layout, W, H } from './layout'
import './styles.css'
import './room-roles.css'

const initial: Settings = {
  rooms: 30,
  seed: 13,
  max_degree: 4,
  hallway_probability: 0.25,
  difficulty: 'normal',
  level: 'relaxed',
}
const key = (a: number, b: number) => (a < b ? a + ':' + b : b + ':' + a)

const symbols = {
  entrance: [DoorOpen, 'Entrance', '#55eab1'],
  mob: [Swords, 'Mob', '#c6d9ed'],
  elite: [ShieldAlert, 'Elite', '#fc98bd'],
  key_mob: [KeyRound, 'Key mob', '#ffd075'],
  locked_reward: [LockKeyhole, 'Locked reward', '#ffd075'],
  merchant: [Store, 'Merchant', '#70dbff'],
  rest: [Tent, 'Rest', '#88e7ae'],
  treasure: [Gem, 'Treasure', '#c7a1ff'],
  upgrade: [Hammer, 'Upgrade', '#8dbaff'],
  boss: [Skull, 'Boss / exit', '#ff867d'],
} as const satisfies Record<RoomRole, readonly [typeof DoorOpen, string, string]>

function MapView({ d, show, icons, blocked }: { d: Dungeon; blocked: number | null; show: boolean; icons: boolean }) {
  const impact = d.insights.cuts.find(c => c.room === blocked)
  const lost = new Set(impact?.isolated)
  const { pos, widths } = useMemo(() => layout(d), [d])
  const [zoom, setZoom] = useState(1)
  const [pan, setPan] = useState({ x: 0, y: 0 })
  const drag = useRef<{ x: number; y: number } | null>(null)
  const route = d.shortest_path
  const selected = new Set(route.slice(1).map((v, i) => key(v, route[i])))
  const bound = (v: number, size: number) =>
    Math.max((-size * (zoom - 1)) / 2, Math.min(v, (size * (zoom - 1)) / 2))
  const dx = bound(pan.x, W),
    dy = bound(pan.y, H)
  function adjust(next: number) {
    setZoom(next)
    if (next === 1) setPan({ x: 0, y: 0 })
  }
  return (
    <>
      <svg
        className="map"
        viewBox="0 0 900 540"
        role="img"
        aria-label={`Dungeon from room ${d.entrance} to room ${d.exit_room}, ${d.metrics.final_steps} steps`}
        style={{ touchAction: zoom > 1 ? 'none' : 'auto', cursor: zoom > 1 ? 'grab' : 'default' }}
        onPointerDown={(e) => {
          if (zoom <= 1) return
          e.currentTarget.setPointerCapture(e.pointerId)
          drag.current = { x: e.clientX, y: e.clientY }
        }}
        onPointerMove={(e) => {
          if (!drag.current) return
          const ratio = 1 / (e.currentTarget.getScreenCTM()?.a || 1)
          setPan({
            x: bound(dx + (e.clientX - drag.current.x) * ratio, W),
            y: bound(dy + (e.clientY - drag.current.y) * ratio, H),
          })
          drag.current = { x: e.clientX, y: e.clientY }
        }}
        onLostPointerCapture={() => (drag.current = null)}
      >
        <g
          transform={`translate(${dx + ((1 - zoom) * W) / 2} ${dy + ((1 - zoom) * H) / 2}) scale(${zoom})`}
        >
          {d.hallways.map(([u, v], i) => {
            const lit = show && selected.has(key(u, v))
            const a = pos.get(u)!
            const b = pos.get(v)!
            return (
              <line
                opacity={u === blocked || v === blocked ? 0 : lost.has(u) ? 0.18 : 1}
                key={key(u, v)}
                x1={a.x}
                y1={a.y}
                x2={b.x}
                y2={b.y}
                stroke={lit ? '#ffca79' : '#637c95'}
                strokeWidth={widths[i] * (lit ? 1 : 0.7)}
              />
            )
          })}
          {d.rooms.map((id) => {
            const p = pos.get(id)!
            const [Icon, label, color] = symbols[d.room_roles[id]]
            const source = Object.keys(d.key_pairs).find((k) => d.key_pairs[Number(k)] === id)
            const pairing =
              d.key_pairs[id] !== undefined
                ? ' · Unlocks room ' + d.key_pairs[id]
                : source
                  ? ' · Key in room ' + source
                  : ''
            const type =
              id === d.entrance
                ? 'start'
                : id === d.exit_room
                  ? 'exit'
                  : show && route.includes(id)
                    ? 'route'
                    : ''
            return (
              <g
                key={id}
                transform={`translate(${p.x} ${p.y}) scale(${p.scale})`}
                opacity={lost.has(id) ? 0.24 : 1}
                className={'node ' + (id === blocked ? 'blocked' : type)}
              >
                <title>
                  Room {id} · {label}
                  {pairing} · {d.hallways.filter((e) => e.includes(id)).length} hallways
                </title>
                <rect
                  x={-18}
                  y={-17}
                  width={36}
                  height={34}
                  rx={6}
                  stroke="#0a1119"
                  strokeWidth="6"
                />
                <rect
                  x={-18}
                  y={-17}
                  width={36}
                  height={34}
                  rx={6}
                  stroke="currentColor"
                  strokeWidth="1.8"
                />
                {id === blocked ? <text textAnchor="middle" y="5">×</text> : icons ? (
                  <Icon
                    x={-10}
                    y={-10}
                    size={20}
                    color={type === 'start' || type === 'exit' ? '#0b1924' : color}
                  />
                ) : (
                  <text textAnchor="middle" y="5">
                    {id}
                  </text>
                )}
              </g>
            )
          })}
        </g>
      </svg>
      <div className="tools">
        <button
          title="Zoom out"
          disabled={zoom <= 1}
          onClick={() => adjust(Math.max(1, zoom / 1.5))}
        >
          <Minus />
        </button>
        <button title="Reset view" onClick={() => adjust(1)}>
          <Scan />
        </button>
        <button
          title="Zoom in"
          disabled={zoom >= 16}
          onClick={() => adjust(Math.min(16, zoom * 1.5))}
        >
          <Plus />
        </button>
      </div>
    </>
  )
}

function App() {
  const [d, setDungeon] = useState<Dungeon>()
  const [settings, set] = useState(initial)
  const [seed, setSeed] = useState(String(initial.seed))
  const [busy, setBusy] = useState(true)
  const [analysis, setAnalysis] = useState(false)
  const [blocked, setBlocked] = useState<number | null>(null)
  const [icons, setIcons] = useState(true)
  const [show, setShow] = useState(true)
  const [error, setError] = useState('')
  const [online, setOnline] = useState<boolean>()
  const [copied, setCopied] = useState(false)
  const current = useRef<AbortController | null>(null)
  async function load(options: Settings) {
    current.current?.abort()
    const controller = new AbortController()
    current.current = controller
    setBusy(true)
    setError('')
    setCopied(false)
    const timer = setTimeout(() => controller.abort('timeout'), 30000)
    try {
      const result = await generate(options, controller.signal)
      if (controller !== current.current) return
      setBlocked(null)
      setDungeon(result)
      setOnline(true)
      setSeed(String(result.seed))
    } catch (e) {
      if (controller !== current.current) return
      setError(
        controller.signal.aborted
          ? 'Generation timed out. Try a smaller dungeon.'
          : e instanceof Error
            ? e.message
            : 'Generation failed.',
      )
    } finally {
      clearTimeout(timer)
      if (controller === current.current) setBusy(false)
    }
  }
  useEffect(() => {
    void load(initial)
    const controller = new AbortController()
    async function ping() {
      try {
        const r = await fetch('/health', { signal: controller.signal })
        setOnline(r.ok && (await r.json()).status === 'ok')
      } catch {
        if (!controller.signal.aborted) setOnline(false)
      }
    }
    void ping()
    const interval = setInterval(ping, 15000)
    return () => {
      clearInterval(interval)
      controller.abort()
      current.current?.abort()
    }
  }, [])
  function download() {
    const a = document.createElement('a')
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(d, null, 2)], { type: 'application/json' }),
    )
    a.download = 'dungeon-' + d?.seed + '.json'
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 1000)
  }
  function slider(
    label: string,
    value: number,
    min: number,
    max: number,
    update: (v: number) => void,
    unit = '',
  ) {
    return (
      <label className="control">
        <span>
          {label}
          <output>
            {value}
            {unit}
          </output>
        </span>
        <input
          type="range"
          min={min}
          max={max}
          value={value}
          onChange={(e) => update(+e.target.value)}
          style={{
            background: `linear-gradient(to right,var(--mint) ${(100 * (value - min)) / (max - min)}%,#34414e 0)`,
          }}
        />
      </label>
    )
  }
  return (
    <>
      <header>
        <nav>
          <h1>
            <Castle size={29} strokeWidth={2.3} />
            Dungeon<span>Forge</span>
          </h1>
          <div className="right">
            <small className={online ? 'online' : ''}>
              {online === undefined ? 'Checking API' : online ? 'API connected' : 'API offline'}
            </small>
            <button aria-label="Export JSON" className="outline" disabled={!d} onClick={download}>
              <Download />
              Export JSON
            </button>
          </div>
        </nav>
      </header>
      <main>
        <aside className="sidebar">
          <div className="view-tabs">
            <button aria-pressed={!analysis} onClick={() => {setBlocked(null); setAnalysis(false)}}><SlidersHorizontal/>Generator</button>
            <button aria-pressed={analysis} disabled={!d || busy} onClick={() => setAnalysis(true)}><ChartColumn/>Analytics</button>
          </div>
          {analysis && d && <Insights d={d} selected={blocked} select={setBlocked} />}
        <form hidden={analysis}
          onSubmit={(e) => {
            e.preventDefault()
            void load({ ...settings, seed: seed === '' ? null : Number(seed) })
          }}
        >
          <h2>
            <SlidersHorizontal />
            Generator
          </h2>
          <fieldset disabled={busy}>
            <label htmlFor="seed">Seed</label>
            <div className="seed">
              <input
                id="seed"
                type="text"
                inputMode="numeric"
                pattern="[0-9]*"
                placeholder="Random"
                value={seed}
                onChange={(e) => {
                  setSeed(e.target.value)
                  e.target.setCustomValidity(
                    Number(e.target.value) > Number.MAX_SAFE_INTEGER
                      ? 'Maximum seed is 9007199254740991'
                      : '',
                  )
                }}
              />
              <button
                title="Randomize seed"
                type="button"
                onClick={() => {
                  setSeed(String(crypto.getRandomValues(new Uint32Array(1))[0]))
                  document.querySelector<HTMLInputElement>('#seed')?.setCustomValidity('')
                }}
              >
                <Dices />
              </button>
            </div>
            {slider('Rooms', settings.rooms, 2, 100, (rooms) => set({ ...settings, rooms }))}
            {slider(
              'Extra hallway chance',
              Math.round(settings.hallway_probability * 100),
              0,
              100,
              (v) => set({ ...settings, hallway_probability: v / 100 }),
              '%',
            )}
            <div role="group" aria-label="Maximum degree">
              Maximum degree
              <div className="seg">
                {[2, 3, 4].map((n) => (
                  <button
                    key={n}
                    type="button"
                    aria-pressed={settings.max_degree === n}
                    onClick={() => set({ ...settings, max_degree: n })}
                  >
                    {n}
                  </button>
                ))}
              </div>
            </div>
            <label className="level">
              Relaxation level
              <select
                value={settings.level}
                onChange={(e) => set({ ...settings, level: e.target.value as Settings['level'] })}
              >
                <option value="strict">Strict</option>
                <option value="extended">Extended</option>
                <option value="relaxed">Relaxed</option>
              </select>
              <ChevronDown />
            </label>
            <div role="group" aria-label="Difficulty">
              Difficulty
              <div className="seg">
                {(['easy', 'normal', 'hard'] as const).map((difficulty) => (
                  <button
                    key={difficulty}
                    type="button"
                    aria-pressed={settings.difficulty === difficulty}
                    onClick={() => set({ ...settings, difficulty })}
                  >
                    {difficulty[0].toUpperCase() + difficulty.slice(1)}
                  </button>
                ))}
              </div>
            </div>
            <button className="generate">
              {busy ? <LoaderCircle className="spin" /> : <Sparkles />}
              {busy ? 'Generating…' : 'Generate dungeon'}
            </button>
          </fieldset>
          {d && error && <p role="alert">{error}</p>}
        </form>
        </aside>
        <section>
          <div className="top">
            <h2>Dungeon map</h2>
            {d && (
              <button
                className="copy"
                title="Copy displayed seed"
                onClick={async () => {
                  try {
                    await navigator.clipboard.writeText(String(d.seed))
                    setCopied(true)
                    setTimeout(() => setCopied(false), 1500)
                  } catch {
                    setError('Copy the displayed seed manually.')
                  }
                }}
              >
                {copied ? 'Copied' : '#' + d.seed}
                {copied ? <Check /> : <Copy />}
              </button>
            )}
            <button
              className="toggle"
              role="switch"
              disabled={blocked !== null}
              aria-checked={show && blocked === null}
              onClick={() => setShow(!show)}
            >
              Shortest path
              <i />
            </button>
          </div>
          <div className="canvas">
            {d ? (
              <MapView key={JSON.stringify(d)} d={d} show={show && blocked === null} icons={icons} blocked={blocked} />
            ) : (
              <p role={busy ? 'status' : 'alert'} style={{maxWidth: 460}}>
                {busy ? 'Generating dungeon…' : error || 'Choose settings and generate a dungeon.'}
              </p>
            )}
          </div>
          <div className="legend">
            <button className="role-toggle" onClick={() => setIcons(!icons)}>
              {icons ? 'Show room IDs' : 'Show roles'}
            </button>
            {d && <b>{d.difficulty}</b>}
          </div>
          {icons && d && (
            <div className="roles">
              {Object.entries(symbols).map(([role, [Icon, label, color]]) => {
                const count = Object.values(d.room_roles).filter((r) => r === role).length
                return count ? (
                  <span key={role}>
                    <Icon size={16} color={color} />
                    {label} <b>{count}</b>
                  </span>
                ) : null
              })}
            </div>
          )}
          <div className="metrics" aria-live="polite">
            {(
              [
                [Boxes, 'Rooms', d?.rooms.length],
                [Workflow, 'Hallways', d?.hallways.length],
                [Waypoints, 'Cycles', d?.metrics.cycles],
                [Route, 'Exit steps', d?.metrics.final_steps],
              ] as const
            ).map(([Icon, label, value]) => (
              <div key={label}>
                <Icon />
                <span>{label}</span>
                <b>{value ?? '—'}</b>
              </div>
            ))}
          </div>
        </section>
      </main>
    </>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
