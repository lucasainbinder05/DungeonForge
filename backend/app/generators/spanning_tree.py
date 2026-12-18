"""Seeded, degree-constrained tree growth on a complete candidate graph."""

from random import Random

from app.models.dungeon import Dungeon


def generate_spanning_tree(
    n: int, seed: int | None = None, *, max_degree: int = 4
) -> Dungeon:
    """Grow a tree on rooms 0..n-1, or return an empty dungeon for n=0.

    Each new room chooses uniformly among eligible parents. This does not
    sample uniformly from the set of all degree-constrained spanning trees.
    The degree cap must be at least two so every size is feasible.
    """
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 0:
        raise ValueError("n must be nonnegative")
    if isinstance(max_degree, bool) or not isinstance(max_degree, int):
        raise TypeError("max_degree must be an integer")
    if max_degree < 2:
        raise ValueError("max_degree must be at least 2")

    dungeon = Dungeon()
    if n == 0:
        return dungeon

    rng = Random(seed)
    rooms = list(range(n))
    for room in rooms:
        dungeon.add_room(room)

    # A shuffled order samples unconnected rooms without replacement.
    rng.shuffle(rooms)
    eligible = [rooms.pop()]
    for child in rooms:
        index = rng.randrange(len(eligible))
        parent = eligible[index]
        dungeon.add_hallway(parent, child)

        if dungeon.get_degree(parent) == max_degree:
            # Swap and pop avoids shifting the rest of the list.
            eligible[index] = eligible[-1]
            eligible.pop()

        # The new room has degree one, so there is always a next parent.
        eligible.append(child)

    return dungeon
