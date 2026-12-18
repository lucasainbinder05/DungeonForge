import random

from app.models.dungeon import Dungeon
from app.algorithms.traversal import shortest_path_distances

def select_entrance(
    dungeon: Dungeon,
    rng: random.Random
) -> int:
    """Randomly select an entrance from the available rooms"""

    if dungeon.room_count() == 0:
        raise ValueError("Cannot select an entrance from an empty dungeon")

    return rng.choice(sorted(dungeon.adjacency))

def select_exit(
    dungeon: Dungeon,
    entrance: int,
    rng: random.Random
) -> int:
    """Select deepest leaf relative to the entrance"""

    distances = shortest_path_distances(dungeon, entrance)

    if len(distances) != dungeon.room_count():
        raise ValueError("Dungeon must be connected")
    
    max_depth = -1
    candidates = []

    for room, depth in distances.items():
        if room == entrance or dungeon.get_degree(room) != 1:
            continue

        if depth > max_depth:
            max_depth = depth
            candidates = [room]

        elif depth == max_depth:
            candidates.append(room)
        
    if not candidates:
        raise ValueError("No eligible leaves exist")
    
    return rng.choice(sorted(candidates))

def select_endpoints(
    dungeon: Dungeon,
    seed: int | None = None
) -> tuple[int, int]:
    """
    Select an entrance and a maximally distant leaf exit.

    Requires a spanning tree containing at least two rooms.
    """

    if dungeon.room_count() < 2:
        raise ValueError("Dungeon must contain at least two rooms")

    if dungeon.hallway_count() != dungeon.room_count() - 1:
        raise ValueError("Dungeon must be a spanning tree")

    rng = random.Random(seed)

    entrance = select_entrance(dungeon, rng)
    exit_room = select_exit(dungeon, entrance, rng)

    return entrance, exit_room