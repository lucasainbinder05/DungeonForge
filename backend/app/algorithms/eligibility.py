from app.models.dungeon import Dungeon
from app.algorithms.relationships import are_close_relatives


def is_eligible_hallway(
    dungeon: Dungeon,
    room_a: int,
    room_b: int,
    parents: dict[int, int | None],
    exit_room: int,
    max_degree: int = 4
) -> bool:
    """
    Determine structural eligibility for an additional hallway.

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

    if room_a in dungeon.adjacency[room_b]:
        return False

    if dungeon.get_degree(room_a) >= max_degree:
        return False

    if dungeon.get_degree(room_b) >= max_degree:
        return False

    return are_close_relatives(room_a, room_b, parents)