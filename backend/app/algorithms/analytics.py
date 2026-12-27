"""Measure a validated generation result without changing it."""
from dataclasses import dataclass

import networkx as nx
from app.models.dungeon import Dungeon
from app.generators.pipeline import GenerationResult
from app.algorithms.traversal import shortest_path_distances

@dataclass(frozen=True)
class DungeonMetrics:
    rooms: int
    hallways: int
    cycles: int
    optional_edges: int
    tree_steps: int
    solved_steps: int
    final_steps: int
    optional_steps_saved: int


def analyze_dungeon(result: GenerationResult) -> DungeonMetrics:
    """Measure entrance-to-exit distances in hallways at three stages."""
    start, end = result.entrance, result.exit_room
    graph = nx.Graph(result.dungeon.adjacency)
    final_steps = nx.shortest_path_length(graph, start, end)

    # Undo only the optional pass on an independent graph.
    graph.remove_edges_from(result.optional_hallways)
    solved_steps = nx.shortest_path_length(graph, start, end)

    tree = nx.Graph()
    tree.add_edges_from(
        (child, parent) for child, parent in result.parents.items()
        if parent is not None
    )
    return DungeonMetrics(
        rooms=result.dungeon.room_count(),
        hallways=result.dungeon.hallway_count(),
        cycles=result.cycle_count,
        optional_edges=len(result.optional_hallways),
        tree_steps=nx.shortest_path_length(tree, start, end),
        solved_steps=solved_steps,
        final_steps=final_steps,
        optional_steps_saved=solved_steps - final_steps,
    )

def degree_distribution(
    dungeon: Dungeon
) -> dict[int, int]:
    """
    Return the number of rooms belonging to each degree.

    Time complexity: O(V) expected
    """

    distribution = {}

    for room in dungeon.adjacency:
        degree = dungeon.get_degree(room)

        distribution[degree] = distribution.get(degree, 0) + 1
    return distribution

def distance_metrics(
    dungeon: Dungeon
) -> tuple[float, int]:
    """
    Calculate average shortest path length and diameter.

    Time complexity: O(V(V + E))
    Auxiliary space: O(V)
    """

    n = dungeon.room_count()

    if n < 2:
        return 0.0, 0

    total_distance = 0
    diameter = 0
    pair_count = 0

    for source in dungeon.adjacency:

        distances = shortest_path_distances(
            dungeon,
            source
        )

        if len(distances) != n:
            raise ValueError("Dungeon must be connected")

        for target, distance in distances.items():
            if target <= source :
                continue
            # TODO 1: Skip self-pairs and duplicate pairs.
            total_distance += distance
            # TODO 2: Add the current distance to the total.
            pair_count += 1
            # TODO 3: Increment the pair count.
            if distance > diameter:
                diameter = distance
            # TODO 4: Update the diameter if necessary.
    average_distance = total_distance / pair_count
    # TODO 5: Calculate the average distance.

    return average_distance, diameter