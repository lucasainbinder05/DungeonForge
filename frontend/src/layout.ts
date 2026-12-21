import type { Dungeon } from './api'

export const W = 900,
  H = 540
type Drawing = Pick<Dungeon, 'positions' | 'hallways' | 'rooms' | 'entrance' | 'exit_room'>
type Point = { x: number; y: number }
type Edge = [number, number]
const clamp = (x: number, min: number, max: number) => Math.min(max, Math.max(min, x))

// Use only affine transforms here: they preserve the embedding.
function fit(points: Point[], angle: number) {
  const c = Math.cos(angle),
    s = Math.sin(angle)
  const xs = points.map((p) => p.x * c + p.y * s),
    ys = points.map((p) => p.y * c - p.x * s)
  const left = Math.min(...xs),
    right = Math.max(...xs),
    top = Math.min(...ys),
    bottom = Math.max(...ys)
  const dx = Math.min(160, (W - 96) / (right - left)),
    dy = Math.min(160, (H - 96) / (bottom - top))
  return xs.map((x, i) => ({
    x: W / 2 + (x - (left + right) / 2) * dx,
    y: H / 2 + (ys[i] - (top + bottom) / 2) * dy,
  }))
}

// Repel nearby rooms and nonincident corridors. Each participating point
// moves less than half the clearance. A point on a moving segment moves
// at most as far as its faster endpoint, so no vertex can cross a segment.
function relax(points: Point[], edges: Edge[], rounds: number) {
  const n = points.length
  const gap = Math.min(100, 490 / Math.sqrt(n))
  const fx = new Float64Array(n),
    fy = new Float64Array(n),
    limit = new Float64Array(n)
  for (let k = 0; k < rounds; k++) {
    fx.fill(0)
    fy.fill(0)
    limit.fill(14 * (1 - k / rounds) + 0.05)
    for (let i = 0; i < n; i++)
      for (let j = 0; j < i; j++) {
        const x = points[i].x - points[j].x,
          y = points[i].y - points[j].y
        const d = Math.sqrt(x * x + y * y)
        if (!d) return false
        limit[i] = Math.min(limit[i], d * 0.4)
        limit[j] = Math.min(limit[j], d * 0.4)
        const force = (Math.max(0, gap - d) * 0.54 + (gap * gap * 0.025) / d) / d
        fx[i] += x * force
        fy[i] += y * force
        fx[j] -= x * force
        fy[j] -= y * force
      }
    for (const [u, v] of edges) {
      const a = points[u],
        b = points[v],
        dx = b.x - a.x,
        dy = b.y - a.y
      const length2 = dx * dx + dy * dy
      const spring = 0.18 * (1 - (0.65 * gap) / Math.sqrt(length2))
      fx[u] += dx * spring
      fy[u] += dy * spring
      fx[v] -= dx * spring
      fy[v] -= dy * spring
      for (let i = 0; i < n; i++) {
        if (i === u || i === v) continue
        const x = points[i].x - a.x,
          y = points[i].y - a.y
        const t = clamp((x * dx + y * dy) / length2, 0, 1)
        const rx = x - dx * t,
          ry = y - dy * t
        const d = Math.sqrt(rx * rx + ry * ry)
        if (d > gap * 0.83) continue
        if (d < 1e-9) return false
        const safe = d * 0.42
        limit[i] = Math.min(limit[i], safe)
        limit[u] = Math.min(limit[u], safe)
        limit[v] = Math.min(limit[v], safe)
        const push = ((gap * 0.83 - d) * 0.45 * gap * gap) / d / d / d
        const px = rx * push,
          py = ry * push
        fx[i] += px
        fy[i] += py
        fx[u] -= (1 - t) * px
        fy[u] -= (1 - t) * py
        fx[v] -= t * px
        fy[v] -= t * py
      }
    }
    for (let i = 0; i < n; i++) {
      const p = points[i]
      const factor = Math.min(
        0.13 - (0.105 * k) / rounds,
        limit[i] / (Math.hypot(fx[i], fy[i]) || 1),
      )
      p.x = clamp(p.x + fx[i] * factor, 42, W - 42)
      p.y = clamp(p.y + fy[i] * factor, 42, H - 42)
    }
  }
  return true
}

export function layout(d: Drawing) {
  const ids = d.rooms,
    index = new Map(ids.map((id, i) => [id, i]))
  const edges = d.hallways.map(([a, b]): Edge => [index.get(a)!, index.get(b)!])
  const original = ids.map((id) => ({ x: d.positions[id][0], y: d.positions[id][1] }))
  const s = original[index.get(d.entrance)!],
    t = original[index.get(d.exit_room)!]
  const angle = Math.atan2(t.y - s.y, t.x - s.x)
  // Try a few orientations because the viewport is wider than it is tall.
  let best = measure(ids, fit(original, angle), edges)
  for (const offset of [0, Math.PI / 2, Math.PI / 4]) {
    const points = fit(original, angle + offset)
    if (!relax(points, edges, 420)) continue
    const candidate = measure(ids, points, edges)
    if (candidate.score > best.score) best = candidate
  }
  if (best.pos.get(d.entrance)!.x > best.pos.get(d.exit_room)!.x) {
    for (const point of best.pos.values()) point.x = W - point.x
  }
  return best
}

function measure(ids: number[], points: Point[], edges: Edge[]) {
  const sizes = ids.map(() => 1.15)
  const widths = edges.map(() => 7)
  for (let i = 0; i < ids.length; i++) {
    const p = points[i]
    for (let j = 0; j < ids.length; j++) {
      if (i === j) continue
      sizes[i] = Math.min(sizes[i], Math.hypot(p.x - points[j].x, p.y - points[j].y) / 60)
    }
    edges.forEach(([u, v], e) => {
      if (i === u || i === v) return
      const a = points[u],
        b = points[v],
        x = b.x - a.x,
        y = b.y - a.y
      const r = clamp(((p.x - a.x) * x + (p.y - a.y) * y) / (x * x + y * y), 0, 1)
      const dist = Math.hypot(p.x - a.x - r * x, p.y - a.y - r * y)
      sizes[i] = Math.min(sizes[i], dist / 37)
      widths[e] = Math.min(widths[e], dist * 0.32)
    })
  }
  // Two segments sharing a room must separate before leaving its marker.
  for (let i = 0; i < ids.length; i++) {
    const rays = edges.flatMap(([a, b], e) => {
      if (a !== i && b !== i) return []
      const other = points[a === i ? b : a]
      const x = other.x - points[i].x,
        y = other.y - points[i].y,
        len = Math.hypot(x, y)
      return [{ e, x: x / len, y: y / len }]
    })
    for (const a of rays)
      for (const b of rays)
        if (a.e !== b.e) {
          widths[a.e] = Math.min(widths[a.e], 12 * sizes[i] * Math.hypot(a.x - b.x, a.y - b.y))
        }
  }
  const pos = new Map(ids.map((id, i) => [id, { ...points[i], scale: sizes[i] }]))
  const score =
    Math.min(...sizes) + Math.min(...widths) / 6 + sizes.reduce((a, b) => a + b, 0) / ids.length
  return { pos, widths, score }
}
