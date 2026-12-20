"""Final checks for generated dungeons, independent of the search algorithm."""

import networkx as nx

from app.models.dungeon import Dungeon


class DungeonValidationError(ValueError):
    """A completed dungeon violates a generation invariant."""


def validate_dungeon(
    dungeon: Dungeon,
    entrance: int,
    exit_room: int,
    parents: dict[int, int | None],
    *,
    expected_rooms: int,
    max_degree: int = 4,
) -> None:
    """Raise on the first invalid property. Treat parents as the original tree."""
    adj = dungeon.adjacency
    rooms = set(adj)
    if len(rooms) != expected_rooms:
        raise DungeonValidationError(f"Expected {expected_rooms} rooms, found {len(rooms)}")
    if entrance not in rooms or exit_room not in rooms or entrance == exit_room:
        raise DungeonValidationError("Entrance and exit must be present and distinct")

    # Converting to an undirected graph first could hide one-way or dangling edges.
    for room, neighbors in adj.items():
        if room in neighbors:
            raise DungeonValidationError(f"Self-loop at {room}")
        for other in neighbors:
            if other not in rooms:
                raise DungeonValidationError(f"Unknown neighbor {other} at {room}")
            if room not in adj[other]:
                raise DungeonValidationError(f"Asymmetric hallway between {room} and {other}")

    graph = nx.Graph(adj)
    if not nx.is_connected(graph):
        raise DungeonValidationError("Disconnected dungeon")
    if graph.degree[exit_room] != 1:
        raise DungeonValidationError("Exit must have degree one")
    for room, degree in graph.degree:
        if degree > max_degree:
            raise DungeonValidationError(f"Room {room} exceeds degree cap {max_degree}")
        if degree == 1 and room not in (entrance, exit_room):
            raise DungeonValidationError(f"Ordinary dead end at {room}")
    if not nx.check_planarity(graph)[0]:
        raise DungeonValidationError("Nonplanar dungeon")

    # The original tree determines exit depth, even after shortcuts are added.
    if set(parents) != rooms or parents[entrance] is not None:
        raise DungeonValidationError("Invalid parent map or entrance root")

    tree = nx.DiGraph()
    tree.add_nodes_from(rooms)
    for child, parent in parents.items():
        if child == entrance:
            continue
        if parent not in rooms or parent == child:
            raise DungeonValidationError(f"Invalid parent for room {child}")
        if parent not in adj[child]:
            raise DungeonValidationError(f"Missing original hallway {parent}–{child}")
        tree.add_edge(parent, child)

    depths = nx.single_source_shortest_path_length(tree, entrance)
    if len(depths) != len(rooms):
        raise DungeonValidationError("Parent map does not form a rooted tree")
    if depths[exit_room] != max(depths.values()):
        raise DungeonValidationError("Exit must be a deepest leaf of the original tree")
