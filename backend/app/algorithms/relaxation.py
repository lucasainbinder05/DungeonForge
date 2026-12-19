from enum import IntEnum

class RelaxationLevel(IntEnum):
    """Define progressively less restrictive hallway constraints."""

    STRICT = 0
    EXTENDED = 1
    RELAXED = 2


def bounded_tree_distance(
    room_a: int,
    room_b: int,
    parents: dict[int, int | None],
    max_distance: int = 6
) -> int | None:
    """Calculates the original tree distance between two rooms"""

    if room_a not in parents:
        raise ValueError(f"Room {room_a} does not exist")

    if room_b not in parents:
        raise ValueError(f"Room {room_b} does not exist")

    if max_distance < 0:
        raise ValueError("Maximum distance cannot be negative")
    
    if room_a == room_b:
        return 0

    ancestors: dict[int, int] = {}

    current: int | None = room_a
    distance = 0

    while current is not None and distance <= max_distance:
        ancestors[current] = distance
        
        current = parents[current]
        distance += 1
    
    current = room_b
    distance = 0

    while current is not None and distance <= max_distance:
        if current in ancestors:
            total_distance = ancestors[current] + distance
            
            if total_distance <= max_distance:
                return total_distance
        
            return None
        
        current = parents[current]
        distance += 1