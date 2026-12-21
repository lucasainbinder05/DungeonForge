import random

import pytest

from app.algorithms.candidates import (
    get_candidates,
    prioritize_candidates,
    select_most_constrained,
)
from app.models.dungeon import Dungeon
from app.algorithms.relationships import build_parent_map


def make_tree(parents):
    dungeon = Dungeon()

    for room, parent in parents.items():
        dungeon.add_room(room)

        if parent is not None:
            dungeon.add_hallway(parent, room)

    return dungeon


PARENTS = {
    0: None,
    1: 0,
    2: 0,
    3: 1,
    4: 1,
    5: 2,
    6: 2,
    7: 3,
    8: 5,
    9: 7
}


def test_candidates():
    dungeon = make_tree(PARENTS)

    assert get_candidates(
        dungeon, 4, PARENTS, 9
    ) == [2, 3, 5, 6, 7]

    assert get_candidates(
        dungeon, 8, PARENTS, 9
    ) == [6]


def test_priority():
    dungeon = make_tree(PARENTS)

    options = get_candidates(dungeon, 4, PARENTS, 9)

    ranked = prioritize_candidates(
        dungeon, options, 0, random.Random(42)
    )

    assert ranked[0] == 6
    assert sorted(ranked) == options


@pytest.mark.parametrize("seed", [0, 1, 42])
def test_fewest_options(seed):
    dungeon = make_tree(PARENTS)

    result = select_most_constrained(
        dungeon, PARENTS, 0, 9, random.Random(seed)
    )

    assert result == (8, [6])


def test_solved():
    parents = {0: None, 1: 0, 2: 1}
    dungeon = make_tree(parents)

    result = select_most_constrained(
        dungeon, parents, 0, 2, random.Random(42)
    )

    assert result is None


def test_blocked():
    parents = {0: None, 1: 0, 2: 0}
    dungeon = make_tree(parents)

    result = select_most_constrained(
        dungeon, parents, 0, 2, random.Random(42)
    )

    assert result == (1, [])
    
def test_candidate_limit():

    tree = Dungeon()

    for room in range(5):
        tree.add_room(room)

    tree.add_hallway(0, 1)
    tree.add_hallway(0, 2)
    tree.add_hallway(0, 3)
    tree.add_hallway(3, 4)

    parents = build_parent_map(tree, 0)

    unrestricted = get_candidates(
        tree,
        1,
        parents,
        4
    )

    restricted = get_candidates(
        tree,
        1,
        parents,
        4,
        limit=1
    )

    assert len(unrestricted) >= 2

    assert len(restricted) == 1

    assert restricted[0] in unrestricted