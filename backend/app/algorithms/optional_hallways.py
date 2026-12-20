from itertools import combinations
from random import Random

from app.algorithms.eligibility import is_eligible_hallway
from app.algorithms.planarity import preserves_planarity
from app.algorithms.relaxation import RelaxationLevel
from app.models.dungeon import Dungeon


def add_optional_hallways(
    dungeon: Dungeon,
    parents: dict[int, int | None],
    exit_room: int,
    max_degree: int,
    probability: float,
    rng: Random,
) -> list[tuple[int, int]]:
    """Add optional hallways and return the accepted pairs."""

    if probability == 0:
        return []

    pairs = [
        (a, b)
        for a, b in combinations(sorted(dungeon.adjacency), 2)
        if is_eligible_hallway(
            dungeon,
            a,
            b,
            parents,
            exit_room,
            max_degree,
            RelaxationLevel.STRICT
        )
    ]

    rng.shuffle(pairs)

    added = []

    for a, b in pairs:

        if rng.random() >= probability:
            continue

        if (
            dungeon.get_degree(a) >= max_degree
            or dungeon.get_degree(b) >= max_degree
        ):
            continue

        if not preserves_planarity(dungeon, a, b):
            continue

        dungeon.add_hallway(a, b)
        added.append((a, b))

    return added