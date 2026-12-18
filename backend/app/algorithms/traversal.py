"""Iterative traversals for undirected dungeons with integer room IDs."""

from collections import deque

from app.models.dungeon import Dungeon


def _bfs(dungeon: Dungeon, start: int, seen: set[int]) -> list[int]:
    """Visit a fresh component, sharing seen across component searches."""
    seen.add(start)
    queue = deque([start])
    order = []

    while queue:
        room = queue.popleft()
        order.append(room)
        for neighbor in sorted(dungeon.get_neighbors(room)):
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append(neighbor)

    return order


def bfs(dungeon: Dungeon, start: int) -> list[int]:
    """Return rooms in breadth-first order, breaking neighbor ties by ID."""
    if start not in dungeon.adjacency:
        raise ValueError(f"Room {start} does not exist")
    return _bfs(dungeon, start, set())


def dfs(dungeon: Dungeon, start: int) -> list[int]:
    """Return recursive DFS preorder, using an explicit stack for long paths."""
    if start not in dungeon.adjacency:
        raise ValueError(f"Room {start} does not exist")

    seen = {start}
    order = [start]
    # Each iterator remembers where to resume after exploring a child.
    stack = [iter(sorted(dungeon.get_neighbors(start)))]
    while stack:
        neighbor = next(stack[-1], None)
        if neighbor is None:
            stack.pop()
        elif neighbor not in seen:
            seen.add(neighbor)
            order.append(neighbor)
            stack.append(iter(sorted(dungeon.get_neighbors(neighbor))))

    return order


def is_connected(dungeon: Dungeon) -> bool:
    """Return whether all rooms are mutually reachable. Empty dungeons return False."""
    if not dungeon.adjacency:
        return False
    start = next(iter(dungeon.adjacency))
    return len(bfs(dungeon, start)) == dungeon.room_count()


def connected_components(dungeon: Dungeon) -> list[set[int]]:
    """Return disjoint groups of reachable rooms, ordered by smallest room ID."""
    seen: set[int] = set()
    components = []
    for room in sorted(dungeon.adjacency):
        if room not in seen:
            components.append(set(_bfs(dungeon, room, seen)))
    return components


def shortest_path_distances(
    dungeon: Dungeon,
    start: int
) -> dict[int, int]:
    """Calculate shortest-path distances from a starting room using BFS."""

    if start not in dungeon.adjacency:
        raise ValueError(f"Room {start} does not exist")

    distances = {start:0}
    queue = deque([start])

    while queue:
        current = queue.popleft()

        for neighbor in dungeon.get_neighbors(current):
            if neighbor not in distances:
                distances[neighbor] = distances[current] + 1
                queue.append(neighbor)
    
    return distances

