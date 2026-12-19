import random

from app.models.dungeon import Dungeon
from app.algorithms.candidates import select_most_constrained
from app.algorithms.relaxation import RelaxationLevel


def solve_dead_ends(
    dungeon: Dungeon,
    parents: dict[int, int | None],
    entrance: int,
    exit_room: int,
    rng: random.Random,
    max_degree: int = 4,
    level: RelaxationLevel = RelaxationLevel.STRICT
) -> bool:
    """
    Eliminate ordinary dead ends through recursive backtracking.

    Successful searches preserve added hallways.
    Unsuccessful searches restore the original dungeon.
    """

    selection = select_most_constrained(
        dungeon,
        parents,
        entrance,
        exit_room,
        rng,
        max_degree,
        level
    )

    # Base case 1: All ordinary dead ends have been eliminated.
    if selection is None:
        return True

    room, candidates = selection

    # Base case 2: No valid hallway can resolve this dead end.
    if not candidates:
        return False

    # Explore each possible decision.
    for candidate in candidates:

        dungeon.add_hallway(room, candidate)

        solved = solve_dead_ends(dungeon, 
        parents, 
        entrance, 
        exit_room,
        rng, 
        max_degree, 
        level)

        if solved:
            return True

        dungeon.remove_hallway(room, candidate)

    # Every possible candidate has been exhausted.
    return False