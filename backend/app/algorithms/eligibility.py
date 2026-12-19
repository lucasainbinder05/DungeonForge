from app.models.dungeon import Dungeon
from app.algorithms.relationships import are_close_relatives
from app.algorithms.relaxation import (
    RelaxationLevel,
    bounded_tree_distance,
)


def is_eligible_hallway(
    dungeon: Dungeon,
    room_a: int,
    room_b: int,
    parents: dict[int, int | None],
    exit_room: int,
    max_degree: int = 4,
    level: RelaxationLevel = RelaxationLevel.STRICT
) -> bool:
    """
    Determine hallway eligibility under progressive constraints.

    Planarity is validated separately.
    """

    if room_a not in dungeon.adjacency:
        return False

    if room_b not in dungeon.adjacency:
        return False

    if room_a == room_b:
        return False

    if exit_room in (room_a, room_b):
        return False

    if room_b in dungeon.adjacency[room_a]:
        return False

    if dungeon.get_degree(room_a) >= max_degree:
        return False

    if dungeon.get_degree(room_b) >= max_degree:
        return False

    # Level 0: Strict family relationships
    if level == RelaxationLevel.STRICT:
        return are_close_relatives(room_a, room_b, parents)

    # Level 1: Extended relationships
    if level == RelaxationLevel.EXTENDED:
        return bounded_tree_distance(room_a, room_b, parents, 4) is not None

    # Level 2: Relaxed relationships
    if level == RelaxationLevel.RELAXED:
        return bounded_tree_distance(room_a, room_b, parents, 6) is not None

    raise ValueError(f"Invalid relaxation level: {level}")