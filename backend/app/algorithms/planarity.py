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
    """
    Determine whether a proposed hallway preserves planarity
    using iterative low-degree vertex reduction.
    """

    for room in (room_a, room_b):
        if room not in dungeon.adjacency:
            raise ValueError(f"Room {room} does not exist")

    # Work on an independent adjacency dictionary.
    adj = {
        v: neighbors.copy()
        for v, neighbors in dungeon.adjacency.items()
    }

    # Simulate the proposed hallway.
    if room_a != room_b:
        adj[room_a].add(room_b)
        adj[room_b].add(room_a)

    # Identify initially reducible vertices.
    pending = {
        v for v in adj
        if len(adj[v]) <= 2
    }

    while pending:

        v = pending.pop()
        neighbors = adj.pop(v)

        # Remove incident edges.
        for u in neighbors:
            adj[u].remove(v)

        # Suppress degree-two vertices.
        if len(neighbors) == 2:
            a, b = neighbors

            adj[a].add(b)
            adj[b].add(a)

        # Reconsider affected vertices.
        for u in neighbors:
            if len(adj[u]) <= 2:
                pending.add(u)

    # Every simple graph with fewer than five
    # vertices is planar.
    if len(adj) < 5:
        return True

    # Perform the full check on the reduced graph.
    return nx.check_planarity(nx.Graph(adj))[0]