import random
from copy import deepcopy
from unittest.mock import patch

import pytest

from app.algorithms.backtracking import solve_dead_ends
from app.models.dungeon import Dungeon


PARENTS = {
    0: None,
    1: 0,
    2: 0,
    3: 0,
    4: 3
}


@pytest.fixture
def tree():
    dungeon = Dungeon()

    for room, parent in PARENTS.items():
        dungeon.add_room(room)

        if parent is not None:
            dungeon.add_hallway(parent, room)

    return dungeon


@patch("app.algorithms.backtracking.select_most_constrained")
def test_retries_after_failure(select, tree):
    select.side_effect = [
        (1, [3, 2]),
        (2, []),
        None
    ]

    assert solve_dead_ends(
        tree, PARENTS, 0, 4, random.Random(42)
    )

    assert tree.get_neighbors(1) == {0, 2}
    assert tree.get_neighbors(3) == {0, 4}


@patch("app.algorithms.backtracking.select_most_constrained")
def test_restores_failed_search(select, tree):
    before = deepcopy(tree.adjacency)

    select.side_effect = [
        (1, [3]),
        (2, [])
    ]

    assert not solve_dead_ends(
        tree, PARENTS, 0, 4, random.Random(42)
    )

    assert tree.adjacency == before


def test_real_selection(tree):
    assert solve_dead_ends(
        tree, PARENTS, 0, 4, random.Random(42)
    )

    assert tree.get_neighbors(1) == {0, 2}
    assert tree.get_degree(4) == 1

def test_already_solved():
    dungeon = Dungeon()

    dungeon.add_room(0)
    dungeon.add_room(1)
    dungeon.add_room(2)

    dungeon.add_hallway(0, 1)
    dungeon.add_hallway(1, 2)

    parents = {0: None, 1: 0, 2: 1}

    solved = solve_dead_ends(
        dungeon,
        parents,
        0,
        2,
        random.Random(42)
    )

    assert solved is True
    assert dungeon.hallway_count() == 2


def test_unsolvable_dungeon():
    dungeon = Dungeon()

    dungeon.add_room(0)
    dungeon.add_room(1)
    dungeon.add_room(2)

    dungeon.add_hallway(0, 1)
    dungeon.add_hallway(0, 2)

    parents = {0: None, 1: 0, 2: 0}

    solved = solve_dead_ends(
        dungeon,
        parents,
        0,
        2,
        random.Random(42)
    )

    assert solved is False
    assert dungeon.hallway_count() == 2
