# DungeonForge

Generate a dungeon, block a room and see whether the boss is still reachable. DungeonForge grew out of a Virginia Tech applied combinatorics and graph theory research project.

**Python · FastAPI · NetworkX · React · TypeScript · SVG · Docker · pytest**

![Analytics view with degree distribution and the shortest route highlighted](analytics.png)

## Try it locally

Run these commands from the repository root with Docker Desktop running.

```powershell
docker build -f Dockerfile.demo -t dungeonforge-demo .
docker run --rm -p 127.0.0.1:8080:8000 dungeonforge-demo
```

Open [the map](http://localhost:8080) or [the API explorer](http://localhost:8080/docs). Press Ctrl+C to stop. The demo serves the compiled frontend and API together. For development, run Docker Compose from backend and the Vite dev server from frontend.

## A 60-second walkthrough

1. Generate 30 rooms with seed 13, degree cap 4, 25% extra hallway chance, normal difficulty and relaxed constraints.
2. Toggle room IDs. Compare the shortest route's room count with the step count in **Analytics**. A path with 11 rooms takes 10 hallways.
3. In **Analytics**, select room 17. In the reference run, losing it cut off 23 other rooms, including the boss. Restore it to recover the original view. This experiment treats every hallway as traversable and leaves the exported map intact.
4. Change difficulty with the same seed. The graph stays fixed while the mix of encounters changes. Export JSON to inspect the key and reward pairs.

## How it works

- **Topology.** A degree-bounded spanning tree starts connected. A bounded backtracking search repairs ordinary dead ends, preferring nearby relatives in the original tree. Failed searches can trigger a different tree or seed. The generator protects both endpoint degrees and checks the final graph.
- **Route constraints.** Adding a temporary entrance-to-exit edge reveals which rooms belong to some simple route through the dungeon. The generator limits regions hanging off this core. For 50 rooms, the shortest route must include at least 10 rooms and each side region can contain at most five.
- **Layout.** NetworkX produces an integer planar drawing. The frontend moves vertices within clearance bounds to improve spacing, drawing each hallway as one SVG segment. Hallway lengths on screen have no effect on step counts.
- **Progression.** The classifier preserves the displayed route and recomputes cut vertices after each lock. Two individually safe removals can disconnect a graph when combined. The locked reward rooms can all be removed while keeping the remaining rooms connected.
- **Analytics.** Repeated BFS computes diameter and mean pair distance using one source at a time. With degree capped at four, E ≤ 2V, so this takes O(V²) time and O(V) auxiliary space. A separate low-link DFS records which subtrees each cut disconnects from the entrance. Detecting cuts takes linear time at bounded degree. Listing and sorting the affected room IDs adds output-dependent work. A path alone can produce quadratically many listed IDs.

## API and replay

```powershell
$body = '{"rooms":30,"seed":13,"hallway_probability":0.25}'
Invoke-RestMethod -Method Post -Uri http://localhost:8080/api/v1/dungeons -ContentType application/json -Body $body
```

Reuse the returned seed with the same settings and code version to replay a map. Attempt counts can differ if replay skips earlier failures. The API reports generation time in the Server-Timing header. The downloaded JSON also records that measurement when available. A 409 means generation exhausted its attempts. A 422 indicates invalid settings.

## Correctness and performance

Run from backend with the test dependencies installed, then from frontend.

```powershell
python -m pytest -q
python -m experiments.check_playable
Set-Location ../frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
```

The cut tests compare against NetworkX on all connected graphs in its graph atlas with one to seven vertices, then remove rooms to verify which IDs become unreachable.

The benchmark sends 20 requests per size, using seeds 0–19 and 25% optional hallway probability. It checks connectivity, planarity, diameter, articulation points and accessibility with all reward rooms removed. The reference run used Python 3.12 on Linux and an in-process FastAPI test client. Timings include request handling and serialization, exclude external networking and browser rendering, and vary by machine.

| Rooms | Valid responses | Median API time |
| ---: | ---: | ---: |
| 10 | 20/20 | 4.86 ms |
| 20 | 20/20 | 11.59 ms |
| 30 | 20/20 | 23.81 ms |
| 40 | 20/20 | 45.48 ms |
| 50 | 20/20 | 87.52 ms |

The benchmark covers one settings profile. More restrictive settings may need retries. The interactive generator supports 3–50 rooms. The API also accepts two rooms for the minimum case.
