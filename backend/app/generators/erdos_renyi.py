"""Independent-edge random dungeons for the G(n, p) baseline."""

import random

from app.models.dungeon import Dungeon


def generate_erdos_renyi(n: int, p: float, seed: int | None = None) -> Dungeon:
    """Create rooms 0 through n-1 and independently connect each pair with probability p.

    A local seed makes experiments repeatable without changing global random state.
    Isolated rooms and disconnected layouts are valid outcomes.
    """
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 0:
        raise ValueError("n must be nonnegative")
    if isinstance(p, bool) or not isinstance(p, (int, float)):
        raise TypeError("p must be a number")
    if not 0 <= p <= 1:
        raise ValueError("p must be between 0 and 1")

    rng = random.Random(seed)
    dungeon = Dungeon()
    for room in range(n):
        dungeon.add_room(room)

    # Each unordered pair gets exactly one trial, even if no edge is added.
    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < p:
                dungeon.add_hallway(i, j)

    return dungeon
