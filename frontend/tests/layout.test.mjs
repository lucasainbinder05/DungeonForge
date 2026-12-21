import assert from 'node:assert/strict'
import test from 'node:test'
import { layout, W, H } from '../src/layout.ts'

function side(a, b, c) {
  return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)
}

function verify(d) {
  const { pos, widths } = layout(d)
  assert.equal(pos.size, d.rooms.length)
  assert.equal(widths.length, d.hallways.length)
  for (const p of pos.values()) {
    assert.ok(p.scale > 0 && p.x >= 21 * p.scale && p.x <= W - 21 * p.scale)
    assert.ok(p.y >= 20 * p.scale && p.y <= H - 20 * p.scale)
    for (const q of pos.values()) {
      if (p !== q) assert.ok(Math.hypot(p.x - q.x, p.y - q.y) > 29 * (p.scale + q.scale))
    }
  }
  for (const [i, [u, v]] of d.hallways.entries()) {
    const a = pos.get(u),
      b = pos.get(v)
    assert.ok(widths[i] > 0)
    for (const [id, p] of pos) {
      if (id === u || id === v) continue
      // A radius of 29 encloses the entire room including its border.
      const fromA = Math.hypot(p.x - a.x, p.y - a.y)
      const fromB = Math.hypot(p.x - b.x, p.y - b.y)
      const len = Math.hypot(b.x - a.x, b.y - a.y)
      const dist =
        Math.max(fromA, fromB) ** 2 >= Math.min(fromA, fromB) ** 2 + len ** 2
          ? Math.min(fromA, fromB)
          : Math.abs(side(a, b, p)) / len
      assert.ok(dist > 29 * p.scale + widths[i] / 2, 'hallway touches an unrelated room')
    }
    // Collinear overlaps were already excluded by endpoint clearance.
    for (const [r, s] of d.hallways.slice(0, i)) {
      const c = pos.get(r),
        e = pos.get(s)
      assert.ok(
        side(a, b, c) * side(a, b, e) >= 0 || side(c, e, a) * side(c, e, b) >= 0,
        'crossing',
      )
    }
  }
}

for (const n of [2, 5, 50]) {
  test(`straight path with ${n} nonconsecutive IDs`, () => {
    const rooms = Array.from({ length: n }, (_, i) => 2 * i)
    const d = {
      rooms,
      entrance: 0,
      exit_room: rooms.at(-1),
      positions: Object.fromEntries(rooms.map((id) => [id, [id, 0]])),
      hallways: rooms.slice(1).map((id) => [id - 2, id]),
    }
    const before = structuredClone(d)
    verify(d)
    assert.deepEqual(layout(d), layout(d))
    assert.deepEqual(before, d)
  })
}

test('nested triangles with a narrow gap and two leaf endpoints', () => {
  verify({
    rooms: [0, 1, 2, 3, 4, 5, 6],
    entrance: 0,
    exit_room: 6,
    positions: [
      [0, 0],
      [1, 0],
      [90, 0],
      [45, 40],
      [45, 2],
      [45, 1],
      [91, 0],
    ],
    hallways: [
      [0, 1],
      [1, 2],
      [2, 3],
      [3, 1],
      [1, 4],
      [2, 4],
      [4, 3],
      [4, 5],
      [2, 6],
    ],
  })
})
