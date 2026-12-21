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

export type Dungeon = {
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
  })
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = body?.detail
    const issue = detail?.issues?.[0]
    throw new Error(
      issue
        ? issue.field + ': ' + issue.message
        : (detail?.message ?? 'API unavailable. Start the backend on port 8001 and retry.'),
    )
  }
  if (
    !Array.isArray(body?.rooms) ||
    !Array.isArray(body?.hallways) ||
    !Array.isArray(body?.shortest_path) ||
    !body?.metrics
  ) {
    throw new Error('Unexpected response from the dungeon API.')
  }
  if (!body.positions || !body.room_roles || !body.key_pairs)
    throw new Error('Rebuild the Docker API to enable the new map layout.')
  return body
}
