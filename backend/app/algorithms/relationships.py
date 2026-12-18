from collections import deque

from app.models.dungeon import Dungeon

def build_parent_map(
    dungeon: Dungeon,
    root: int
) -> dict[int, int | None]:
    """Establish parent relationships using a rooted spanning tree.
    The root has no parent"""

    if root not in dungeon.adjacency:
        raise ValueError(f"Room {root} does not exist")

    if dungeon.hallway_count() != dungeon.room_count() - 1:
        raise ValueError("Dungeon must be a spanning tree")

    parents: dict[int, int | None] = {root: None}
    queue = deque([root])

    while queue:
        current = queue.popleft()

        for neighbor in sorted(dungeon.get_neighbors(current)):
            if neighbor not in parents:
                parents[neighbor] = current
                queue.append(neighbor)

    if len(parents) != dungeon.room_count():
        raise ValueError("Dungeon must be connected")
    
    return parents

def are_siblings(
    room_a: int,
    room_b: int,
    parents: dict[int, int | None]
)-> bool:
    """Determine whether two distinct rooms share a parent."""

    if room_a == room_b:
        return False
    
    parent_a = parents[room_a]
    parent_b = parents[room_b]

    return parent_a is not None and parent_a == parent_b

def get_grandparent(
    room: int,
    parents: dict[int, int | None]
) -> int | None:
    """Return a room's grandparent, if one exists."""
    parent = parents[room]

    if parent is None:
        return None
    
    return parents[parent]

def are_cousins(
    room_a: int,
    room_b: int,
    parents: dict[int, int | None]
) -> bool:
    """Determine whether two rooms are first cousins."""

    parent_a = parents[room_a]
    parent_b = parents[room_b]

    if parent_a is None or parent_b is None:
        return False

    return are_siblings(parent_a, parent_b, parents)

def are_avuncular(
    room_a: int,
    room_b: int,
    parents: dict[int, int | None]
) -> bool:
    """Determine whether either room is the other's aunt or uncle."""
    if room_a == room_b:
        return False
    parent_a = parents[room_a]
    parent_b = parents[room_b]

    if parent_a is not None and are_siblings(parent_a, room_b, parents):
        return True
    
    if parent_b is not None and are_siblings(parent_b, room_a, parents):
        return True
    
    return False

def are_close_relatives(
    room_a: int,
    room_b: int,
    parents: dict[int, int | None]
) -> bool:
    """Determine whether two rooms have an allowed family relationship."""

    return (
        are_siblings(room_a, room_b, parents)
        or are_cousins(room_a, room_b, parents)
        or are_avuncular(room_a, room_b, parents)
    )