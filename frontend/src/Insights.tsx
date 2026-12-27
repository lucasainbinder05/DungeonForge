import type { Dungeon } from './api'
import './insights.css'

type Props = { d: Dungeon; selected: number | null; select: (id: number | null) => void }

export function Insights({ d, selected, select }: Props) {
  const { degrees, cuts, diameter, average_distance } = d.insights
  const cut = cuts.find((c) => c.room === selected)
  const peak = Math.max(...Object.values(degrees))
  return (
    <div className="insights">
      <h3>Distance between rooms</h3>
      <div className="distances">
        <div>
          <strong>{average_distance.toFixed(2)}</strong>Mean steps
        </div>
        <div>
          <strong>{diameter}</strong>Diameter
        </div>
        <div>
          <strong>{d.metrics.final_steps}</strong>To boss
        </div>
      </div>
      <h3>Hallways per room</h3>
      {[1, 2, 3, 4].map((k) => (
        <div key={k} className="degree-bar">
          <span>
            {k} {k === 1 ? 'edge' : 'edges'}
          </span>
          <div>
            <i style={{ width: ((degrees[k] ?? 0) / peak) * 100 + '%' }} />
          </div>
          <b>{degrees[k] ?? 0}</b>
        </div>
      ))}
      <h3>
        Articulation points <span>{cuts.length}</span>
      </h3>
      {cuts.length ? (
        <>
          <p>Block one room to see which other rooms the entrance loses access to.</p>
          <select
            aria-label="Block a room"
            value={selected ?? ''}
            onChange={(e) => select(e.target.value === '' ? null : Number(e.target.value))}
          >
            <option value="">No room blocked</option>
            {cuts.map((c) => (
              <option key={c.room} value={c.room}>
                Room {c.room} · {c.isolated.length} cut off
              </option>
            ))}
          </select>
          {cut && (
            <div className="impact" role="status">
              <b>{cut.blocks_exit ? 'Boss unreachable' : 'Boss still reachable'}</b>
              <p>
                {cut.isolated.length} of {d.rooms.length - 1} remaining rooms are dimmed.
              </p>
              <button onClick={() => select(null)}>Restore room {cut.room}</button>
            </div>
          )}
        </>
      ) : (
        <p>No single room separates this map.</p>
      )}
      <h3>Generation</h3>
      <dl>
        {Object.entries({
          'Generator time': d.generation_ms == null ? '—' : d.generation_ms.toFixed(1) + ' ms',
          Attempts: d.attempts,
          'Search nodes': d.run.nodes_visited,
          Backtracks: d.run.backtracks,
          'Budget hits': d.run.budget_hits,
        }).map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      <p>
        Metrics and JSON describe the original map. Each hallway counts as one step, including
        locked routes.
      </p>
    </div>
  )
}
