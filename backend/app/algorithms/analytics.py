"""Measure a validated generation result without changing it."""
from dataclasses import dataclass

import networkx as nx

from app.generators.pipeline import GenerationResult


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
