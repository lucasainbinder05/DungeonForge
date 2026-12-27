import test from 'node:test'
import assert from 'node:assert/strict'
import { generate } from '../src/api.ts'

const request = () => generate({}, new AbortController().signal)
for (const [status, body, message] of [
  [409, { detail: { message: 'Try another seed' } }, /409.*Try another seed/],
  [422, { detail: { issues: [{field: 'rooms', message: 'Too many'}] } }, /422.*rooms: Too many/],
  [502, null, /502.*proxy/],
  [404, {}, /404.*FastAPI/],
  [200, { rooms: [], hallways: [], shortest_path: [], metrics: {}, positions: {}, room_roles: {}, key_pairs: {} }, /missing insights, run/],
]) {
  test('reports generation failure ' + status, async t => {
    t.mock.method(globalThis, 'fetch', async () => Response.json(body, { status }))
    await assert.rejects(request, message)
  })
}

test('reports failed connections', async t => {
  t.mock.method(globalThis, 'fetch', async () => { throw new TypeError('fetch failed') })
  await assert.rejects(request, /Could not reach/)
})
