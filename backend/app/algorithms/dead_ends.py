from app.models.dungeon import Dungeon

def find_dead_ends(
    dungeon: Dungeon,
    entrance: int,
    exit_room: int
) -> list[int]:
    """ Returns all degree-one rooms that aren't the entrance and exit"""

    if entrance not in dungeon.adjacency:
        raise ValueError(f"Room {entrance} does not exist")
    
    if exit_room not in dungeon.adjacency:
        raise ValueError(f"Room {exit_room} does not exist")
    
    dead_ends = []

    for room in dungeon.adjacency:
        if room in (entrance, exit_room):
            continue

        if dungeon.get_degree(room) == 1:
            dead_ends.append(room)
    
    return sorted(dead_ends)