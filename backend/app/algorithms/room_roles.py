"""Assign replayable room metadata without changing the playable graph."""
from random import Random
from typing import Literal

import networkx as nx

Difficulty = Literal["easy", "normal", "hard"]
Role = Literal["entrance", "mob", "elite", "key_mob", "locked_reward", "boss",
               "merchant", "rest", "treasure", "upgrade"]


def classify_rooms(
    graph: nx.Graph, path: list[int], seed: int, difficulty: Difficulty
) -> tuple[dict[int, Role], dict[int, int]]:
    """Return roles and key-room -> reward-room pairs for a validated dungeon."""
    start, boss = path[0], path[-1]
    roles: dict[int, Role] = {room: "mob" for room in sorted(graph)}
    roles[start], roles[boss] = "entrance", "boss"
    pairs: dict[int, int] = {}
    n = len(graph)
    rng = Random(f"roles:{seed}")
    tie = {v: rng.random() for v in roles}
    depth = nx.single_source_shortest_path_length(graph, start)
    detour = nx.multi_source_dijkstra_path_length(graph, path, weight=None)
    open_graph = graph.copy()

    # Protect the displayed route. Recompute cut vertices after EACH lock:
    # two individually safe removals can together isolate a whole region.
    for _ in range(n // 12):
        cuts = set(nx.articulation_points(open_graph))
        options = [v for v in open_graph if roles[v] == "mob" and detour[v]
                   and v not in cuts and depth[v] > 1]
        if not options:
            break
        reward = max(options, key=lambda v: (detour[v], depth[v], tie[v]))
        keys = [v for v in path[1:-1] if roles[v] == "mob" and depth[v] < depth[reward]]
        if not keys:
            break
        key = min(keys, key=lambda v: (abs(depth[v] - depth[reward] / 2), tie[v]))
        roles[key], roles[reward] = "key_mob", "locked_reward"
        pairs[key] = reward
        open_graph.remove_node(reward)

    def assign(role: Role, rank) -> None:
        available = [v for v in roles if roles[v] == "mob"]
        # Keep at least one standard encounter when space permits.
        if len(available) > 1:
            roles[max(available, key=lambda v: (rank(v), tie[v]))] = role

    # Tune encounter frequency independently of the hallway relaxation level.
    elites = {"easy": 0, "normal": n // 12, "hard": n // 6}[difficulty]
    for _ in range(elites):
        assign("elite", lambda v: (depth[v] > 1, detour[v], depth[v]))

    services: list[Role] = ["rest", "treasure", "merchant", "upgrade"]
    for i in range(n // 4 if difficulty == "easy" else n // 5):
        role = services[i % len(services)]
        if role == "rest":
            # Spread checkpoints along the route, starting near the boss.
            checkpoints = [v for v in roles if roles[v] in ("entrance", "rest")]
            spacing = nx.multi_source_dijkstra_path_length(graph, checkpoints, weight=None)
            assign(role, lambda v: (spacing[v] > 1, -detour[v], spacing[v], depth[v]))
        elif role == "treasure":
            assign(role, lambda v: (detour[v], depth[v]))
        else:
            assign(role, lambda v: (graph.degree[v], -detour[v]))
    return roles, pairs
