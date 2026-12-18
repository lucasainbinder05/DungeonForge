import networkx as nx
from app.models.dungeon import Dungeon


def to_networkx(dungeon: Dungeon) -> nx.Graph:
    """Convert a Dungeon into an undirected NetworkX graph."""

    graph = nx.Graph()

    graph.add_nodes_from(dungeon.adjacency)

    for room, neighbors in dungeon.adjacency.items():
        for neighbor in neighbors:
            if room < neighbor:
                graph.add_edge(room, neighbor)
    return graph


def is_planar(dungeon: Dungeon) -> bool:
    """Determine whether the dungeon graph is planar."""

    graph = to_networkx(dungeon)

    planar, _ = nx.check_planarity(graph)

    return planar


def preserves_planarity(
    dungeon: Dungeon,
    room_a: int,
    room_b: int
) -> bool:
    """Determine whether a proposed hallway preserves planarity"""

    if room_a not in dungeon.adjacency:
        raise ValueError(f"Room {room_a} does not exist")
    
    if room_b not in dungeon.adjacency:
        raise ValueError(f"Room {room_b} does not exist")

    graph = to_networkx(dungeon)

    graph.add_edge(room_a, room_b)

    planar, _ = nx.check_planarity(graph)
    return planar