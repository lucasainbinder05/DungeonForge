# DungeonForge

**Generate a dungeon, block a room, and see whether you can still reach the boss.**

[Try the live demo](https://dungeonforge-pyp3.onrender.com) · [Explore the API](https://dungeonforge-pyp3.onrender.com/docs) · [Read the technical walkthrough](docs/README.md)

DungeonForge grew out of a Virginia Tech combinatorics research project. It explores a problem I ran into while generating maps. A dungeon can be connected and have no ordinary dead ends, yet still force players to retrace an entire loop through a single doorway.

![DungeonForge map and analytics dashboard showing the highlighted route and room connectivity](docs/analytics.png)

## Try a bottleneck in 30 seconds

1. Generate **30 rooms** with **seed 13**, normal difficulty, relaxed constraints, degree cap 4, and a 25% extra hallway chance.
2. Show room IDs and follow the highlighted path. It takes **10 steps** through **11 rooms**.
3. Open **Analytics** and block room **17**. The entrance loses access to **23 other rooms**, including the boss. Restore the room to recover the original map.

The simulation treats every hallway as traversable. It leaves the exported dungeon unchanged.

## How it works

| Stage | Design decision |
| --- | --- |
| Generate | Build a degree-bounded spanning tree so every room starts reachable. Use bounded backtracking to add hallways and repair ordinary dead ends. |
| Control detours | Limit the size of regions attached to the main routes through a single room. A 50-room dungeon needs at least 10 rooms on its shortest route and allows at most five rooms per side region. |
| Draw | Use NetworkX to compute a planar layout. The React and TypeScript frontend adjusts spacing and renders each hallway as a straight SVG segment. |
| Assign encounters | Keep rewards optional by checking connectivity as locked rooms are selected. Difficulty changes encounters while preserving the map for the same seed and graph settings. |
| Analyze | Breadth-first search measures shortest paths and diameter. A low-link depth-first search identifies articulation points and the rooms each one cuts off. |

## Run locally

With Docker running, execute these commands from the repository root.

```sh
docker build -f Dockerfile.demo -t dungeonforge-demo .
docker run --rm -p 127.0.0.1:8080:8000 dungeonforge-demo
```

Open [the app](http://localhost:8080) or [FastAPI's interactive docs](http://localhost:8080/docs). The image serves the frontend and API together.

## Test and benchmark

The test suite compares bottleneck detection against NetworkX on every connected graph in its graph atlas with up to seven vertices. It also removes rooms and checks which remaining rooms actually become unreachable.

In a local benchmark, **100 of 100 requests** passed validation across five sizes from 10 to 50 rooms. Median API time for 50 rooms was **87.52 ms** using an in-process FastAPI client, excluding network and browser time. [See the settings, results, and reproduction steps](docs/README.md#correctness-and-performance).
