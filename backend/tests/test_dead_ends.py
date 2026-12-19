import pytest

from app.models.dungeon import Dungeon
from app.algorithms.dead_ends import find_dead_ends


@pytest.fixture
def tree():
    dungeon = Dungeon()

    for room in range(9):
        dungeon.add_room(room)

    edges = [
        (0, 1),
        (0, 2),
        (1, 3),
        (1, 4),
        (2, 5),
        (2, 6),
        (3, 7),
        (7, 8),
    ]

    for a, b in edges:
        dungeon.add_hallway(a, b)

    return dungeon


def test_find_dead_ends(tree):
    assert find_dead_ends(tree, 0, 8) == [4, 5, 6]


def test_protected_entrance(tree):
    assert find_dead_ends(tree, 4, 8) == [5, 6]


def test_protected_exit(tree):
    assert 8 not in find_dead_ends(tree, 0, 8)


@pytest.mark.parametrize("entrance,exit_room", [
    (99, 8),
    (0, 99),
    (98, 99),
])
def test_invalid_endpoints(tree, entrance, exit_room):
    with pytest.raises(ValueError):
        find_dead_ends(tree, entrance, exit_room)


def test_dead_end_reduction(tree):
    tree.add_hallway(4, 5)

    assert find_dead_ends(tree, 0, 8) == [6]


def test_remove_hallway(tree):
    tree.remove_hallway(0, 1)

    assert 1 not in tree.get_neighbors(0)
    assert 0 not in tree.get_neighbors(1)
    assert tree.hallway_count() == 7


def test_remove_nonexistent_hallway(tree):
    with pytest.raises(ValueError):
        tree.remove_hallway(4, 5)


@pytest.mark.parametrize("a,b", [
    (0, 99),
    (99, 0),
])
def test_remove_missing_room(tree, a, b):
    with pytest.raises(ValueError):
        tree.remove_hallway(a, b)


def test_backtracking_restores_dead_ends(tree):
    original = find_dead_ends(tree, 0, 8)

    tree.add_hallway(4, 5)
    tree.remove_hallway(4, 5)

    assert find_dead_ends(tree, 0, 8) == original
    assert tree.hallway_count() == 8