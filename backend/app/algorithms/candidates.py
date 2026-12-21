import random

from app.models.dungeon import Dungeon
from app.algorithms.eligibility import is_eligible_hallway
from app.algorithms.planarity import preserves_planarity
from app.algorithms.relaxation import RelaxationLevel
from app.algorithms.dead_ends import find_dead_ends

def get_candidates(
    dungeon: Dungeon,
    room: int,
    parents: dict[int, int | None],
    exit_room: int,
    max_degree: int = 4,
    level: RelaxationLevel = RelaxationLevel.STRICT,
    *,
    limit: int | None = None
) -> list[int]:
    """
    Return structurally eligible and planar hallway destinations
    for a specified room.

    When a limit is supplied, stop after finding that many eligible candidates
    """

    if room not in dungeon.adjacency:
        raise ValueError(f"Room {room} does not exist")
    
    if limit is not None and limit < 1:
        raise ValueError("Candidate limit must be positive")

    candidates = []

    for target in dungeon.adjacency:

        if not is_eligible_hallway(
            dungeon,
            room,
            target,
            parents,
            exit_room,
            max_degree,
            level
        ):
            continue

        if not preserves_planarity(dungeon, room, target):
            continue

        candidates.append(target)
        
        if limit is not None and len(candidates) >= limit:
            break

    return sorted(candidates)

def prioritize_candidates(
    dungeon: Dungeon,
    candidates: list[int],
    entrance: int,
    rng: random.Random
) -> list[int]:
    """
    Prioritize connections that eliminate two ordinary dead ends.
    Randomize candidates within each priority group.
    """

    dead_end_candidates = []
    other_candidates = []

    for candidate in candidates:

        if dungeon.get_degree(candidate) == 1 and candidate != entrance:
            dead_end_candidates.append(candidate)
        else:
            other_candidates.append(candidate)

    rng.shuffle(dead_end_candidates)
    rng.shuffle(other_candidates)

    return dead_end_candidates + other_candidates

def select_most_constrained(
    dungeon: Dungeon,
    parents: dict[int, int | None],
    entrance: int,
    exit_room: int,
    rng: random.Random,
    max_degree: int = 4,
    level: RelaxationLevel = RelaxationLevel.STRICT
) -> tuple[int, list[int]] | None:
    """Select the ordinary dead end with the fewest valid candidates."""

    dead_ends = find_dead_ends(dungeon, entrance, exit_room)

    if not dead_ends:
        return None

    rng.shuffle(dead_ends)

    selected_room = dead_ends[0]
    selected_candidates = []
    minimum_count: int | None = None

    for room in dead_ends:

        candidates = get_candidates(
            dungeon,
            room,
            parents,
            exit_room,
            max_degree,
            level,
            limit=minimum_count
        )

        if not candidates:
            return room, []

        if minimum_count is None or len(candidates) < minimum_count:
            minimum_count = len(candidates)
            selected_room = room
            selected_candidates = candidates

    ranked_candidates = prioritize_candidates(
        dungeon,
        selected_candidates,
        entrance,
        rng
    )

    return selected_room, ranked_candidates