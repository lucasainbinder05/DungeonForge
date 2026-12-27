export type RoomRole =
  | 'entrance'
  | 'mob'
  | 'elite'
  | 'key_mob'
  | 'locked_reward'
  | 'boss'
  | 'merchant'
  | 'rest'
  | 'treasure'
  | 'upgrade'

export type Settings = {
  rooms: number
  seed: number | null
  max_degree: number
  hallway_probability: number
  difficulty: 'easy' | 'normal' | 'hard'
  level: 'strict' | 'extended' | 'relaxed'
}

export type Cut = { room: number; isolated: number[]; blocks_exit: boolean }

export type Dungeon = {
  insights: { degrees: Record<number, number>; cuts: Cut[]; diameter: number; average_distance: number }
  run: { nodes_visited: number; backtracks: number; budget_hits: number }
  generation_ms?: number
  seed: number
  entrance: number
  exit_room: number
  rooms: number[]
  hallways: [number, number][]
  shortest_path: number[]
  metrics: { cycles: number; final_steps: number; optional_edges: number }
  attempts: number
  difficulty: Settings['difficulty']
  room_roles: Record<number, RoomRole>
  key_pairs: Record<number, number>
  positions: Record<number, [number, number]>
}

export async function generate(settings: Settings, signal: AbortSignal): Promise<Dungeon> {
  const response = await fetch('/api/v1/dungeons', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(settings),
    signal,
  }).catch((error) => {
    if (signal.aborted) throw error
    throw new Error('Could not reach /api/v1/dungeons. Check the API connection and try again.')
  })
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = body?.detail
    const issue = detail?.issues?.[0]
    const reason = issue
      ? issue.field + ': ' + issue.message
      : detail?.message ?? (typeof detail === 'string' ? detail : undefined)
    const fallback = response.status === 404 || response.status === 405
      ? 'Check that this site routes /api/v1/dungeons to FastAPI.'
      : 'Check the API or proxy logs for this request.'
    throw new Error('HTTP ' + response.status + ' · ' + (reason || fallback))
  }
  if (
    !Array.isArray(body?.rooms) ||
    !Array.isArray(body?.hallways) ||
    !Array.isArray(body?.shortest_path) ||
    !body?.metrics
  ) {
    throw new Error('Unexpected response from the dungeon API.')
  }
  const missing = ['insights', 'run', 'positions', 'room_roles', 'key_pairs'].filter(
    field => body[field] == null,
  )
  if (missing.length)
    throw new Error('API response missing ' + missing.join(', ') + '. Check that the frontend and API versions match.')
  const ms = response.headers.get('server-timing')?.match(/generation;dur=([0-9.]+)/)
  if (ms) body.generation_ms = Number(ms[1])
  return body
}
