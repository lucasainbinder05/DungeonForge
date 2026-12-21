"""Gameplay generation. Keep the experimental pipeline available for benchmarks."""

from random import Random

import networkx as nx

from app.algorithms.backtracking import (
    SearchBudgetExceeded,
    required_level,
    solve_dead_ends,
)
from app.algorithms.eligibility import is_eligible_hallway
from app.algorithms.planarity import preserves_planarity
from app.algorithms.relationships import build_parent_map
from app.algorithms.relaxation import RelaxationLevel
from app.algorithms.validation import DungeonValidationError, validate_dungeon
from app.generators.pipeline import (
    GenerationFailed,
    GenerationResult,
    add_optional_hallways,
)
from app.generators.spanning_tree import generate_spanning_tree
from app.models.search_stats import SearchStats
from app.models.dungeon import Dungeon


def minimum_route_rooms(n: int) -> int:
    """Count both endpoints. Keep the two-room API case playable."""
    return min(n, max(3, (n + 4) // 5))


def side_room_limit(n: int) -> int:
    """Maximum rooms per single-junction region, excluding the junction."""
    return max(3, n // 10)


def route_rooms(graph, start, end):
    """Rooms on at least one simple start-to-end path, without enumerating paths."""
    # A path plus a temporary closing edge is a cycle through that edge.
    augmented = graph.copy()
    augmented.add_edge(start, end)
    return next(
        block
        for block in nx.biconnected_components(augmented)
        if start in block and end in block
    )


def side_regions(graph, core):
    return list(nx.connected_components(graph.subgraph(set(graph) - core)))


def connect_branches(tree, parents, start, end, cap, level, stats):
    """Prefer a hallway between two large hanging regions with different anchors."""
    g = nx.Graph(tree.adjacency)
    core = route_rooms(g, start, end)
    limit = side_room_limit(len(g))
    while True:
        regions = side_regions(g, core)
        big = [part for part in regions if len(part) > limit]
        if not big:
            return True

        # A branch outside the endpoint block attaches to the block at one room.
        anchors = {}
        for c in regions:
            anchor = next(w for u in c for w in g[u] if w in core)
            anchors.update(dict.fromkeys(c, anchor))
        sizes = {v: len(c) for c in regions for v in c}
        links = []
        for a in sorted(set.union(*big)):
            if g.degree[a] >= cap:
                continue
            for b in sorted(set(g) - {start, end}):
                # Connecting regions that share an anchor leaves a larger trap.
                if anchors[a] == anchors.get(b, b):
                    continue
                if sizes.get(b, 0) > limit and a > b:
                    continue
                if not is_eligible_hallway(tree, a, b, parents, end, cap, level):
                    continue
                tier = required_level(a, b, parents)
                pair = sizes.get(b, 0) > limit
                links.append((not pair, tier, -sizes[a] - sizes.get(b, 0), a, b))

        for _, tier, _, a, b in sorted(links):
            if not preserves_planarity(tree, a, b):
                continue
            g.add_edge(a, b)
            # A repair must not turn into a shortcut that skips the main route.
            if nx.shortest_path_length(g, start, end) + 1 < minimum_route_rooms(len(g)):
                g.remove_edge(a, b)
                continue
            after = route_rooms(g, start, end)
            if a not in after or b not in after or not core < after:
                g.remove_edge(a, b)
                continue
            tree.add_hallway(a, b)
            stats.extended_edges += int(tier == RelaxationLevel.EXTENDED)
            stats.relaxed_edges += int(tier == RelaxationLevel.RELAXED)
            core = after
            break
        else:
            return False


def fits_routes(graph, start, end):
    """Check the shortest playable route and every forced detour separately."""
    if graph.degree[start] != 1 or graph.degree[end] != 1:
        return False
    if not nx.has_path(graph, start, end):
        return False
    if nx.shortest_path_length(graph, start, end) + 1 < minimum_route_rooms(len(graph)):
        return False
    limit = side_room_limit(len(graph))
    core = route_rooms(graph, start, end)
    return all(len(c) <= limit for c in side_regions(graph, core))


def corridor_tree(n, cap, rng):
    """Retry with short spurs on a longer path. The normal solver still closes them."""
    tree = Dungeon()
    ids = list(range(n))
    for v in ids:
        tree.add_room(v)
    rng.shuffle(ids)
    head = ids.pop()
    while ids:
        nxt = ids.pop()
        tree.add_hallway(head, nxt)
        head = nxt
        if cap > 2 and len(ids) >= 4 and rng.random() < 0.65:
            branch = head
            for _ in range(rng.randint(1, 2)):
                child = ids.pop()
                tree.add_hallway(branch, child)
                branch = child
            # Leave space for a sibling or avuncular link.
            nxt = ids.pop()
            tree.add_hallway(head, nxt)
            head = nxt
    return tree


def generate_dungeon(
    n,
    seed=None,
    *,
    max_degree=4,
    hallway_probability=0.0,
    level=RelaxationLevel.RELAXED,
    max_attempts=25,
):
    """Called with the API's validated settings. Replay uses the successful seed."""
    seeds = Random(seed)
    attempts = []
    for i in range(max_attempts):
        # Try local repairs first. Only a failed attempt can trigger the
        # short-spur fallback. Pair the two attempts for deterministic replay.
        if i % 2 == 0:
            current = seed if i == 0 and seed is not None else seeds.getrandbits(53)
        rng = Random(current)
        tree = (
            generate_spanning_tree(n, seed=current, max_degree=max_degree)
            if i % 2 == 0
            else corridor_tree(n, max_degree, rng)
        )
        graph = nx.Graph(tree.adjacency)

        def farthest(source):
            distance = nx.single_source_shortest_path_length(graph, source)
            depth = max(distance.values())
            return rng.choice(sorted(v for v in graph if distance[v] == depth))

        start = farthest(rng.choice(sorted(graph)))
        end = farthest(start)
        parents = build_parent_map(tree, start)
        stats = SearchStats()
        attempts.append(stats)
        try:
            solved = solve_dead_ends(
                tree,
                parents,
                start,
                end,
                rng,
                max_degree=max_degree,
                level=level,
                stats=stats,
            )
        except SearchBudgetExceeded:
            continue
        if not solved or tree.get_degree(start) != 1:
            continue
        # Adding hallways can never lengthen an existing shortest path.
        if nx.shortest_path_length(nx.Graph(tree.adjacency), start, end) + 1 < minimum_route_rooms(n):
            continue
        if not connect_branches(tree, parents, start, end, max_degree, level, stats):
            continue

        def as_graph():
            g = nx.Graph()
            g.add_edges_from(
                sorted(
                    (u, v) for u in tree.adjacency for v in tree.adjacency[u] if u < v
                )
            )
            return g

        if not fits_routes(as_graph(), start, end):
            continue
        added = add_optional_hallways(
            tree,
            parents,
            end,
            max_degree,
            hallway_probability,
            Random(f"optional:{current}"),
        )
        # Keep the base seed stable across probabilities. Roll back the
        # optional suffix if a shortcut breaks either gameplay limit.
        while added and not fits_routes(as_graph(), start, end):
            tree.remove_hallway(*added.pop())
        validate_dungeon(
            tree, start, end, parents, expected_rooms=n, max_degree=max_degree
        )
        if not fits_routes(as_graph(), start, end):
            raise DungeonValidationError("Invalid endpoint, route length or side region")
        return GenerationResult(tree, start, end, parents, current, attempts, added)
    raise GenerationFailed(attempts)
