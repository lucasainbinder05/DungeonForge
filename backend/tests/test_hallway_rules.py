import pytest

from app.algorithms.eligibility import is_eligible_hallway
from app.algorithms.relationships import (
    are_avuncular,
    are_close_relatives,
    are_cousins,
    are_siblings,
    build_parent_map,
    get_grandparent,
)
from app.models.dungeon import Dungeon


PARENTS = {
    0: None,
    1: 0,
    2: 0,
    3: 1,
    4: 1,
    5: 2,
    6: 2,
    7: 3,
    8: 5
}


@pytest.fixture
def tree():
    dungeon = Dungeon()

    for room, parent in PARENTS.items():
        dungeon.add_room(room)

        if parent is not None:
            dungeon.add_hallway(room, parent)

    return dungeon


def test_parent_map(tree):
    assert build_parent_map(tree, 0) == PARENTS
    assert get_grandparent(7, PARENTS) == 1
    assert get_grandparent(1, PARENTS) is None
    assert get_grandparent(0, PARENTS) is None


def test_invalid_trees(tree):
    with pytest.raises(ValueError):
        build_parent_map(tree, 99)

    tree.add_hallway(3, 4)

    with pytest.raises(ValueError):
        build_parent_map(tree, 0)

    # E = V - 1, but the graph is disconnected.
    tree.add_room(99)

    with pytest.raises(ValueError):
        build_parent_map(tree, 0)


@pytest.mark.parametrize("a,b,expected", [
    (3, 4, are_siblings),
    (3, 5, are_cousins),
    (2, 3, are_avuncular),
    (0, 1, None),
    (3, 3, None),
    (7, 8, None),
    (1, 7, None),
])
def test_relationships(a, b, expected):
    for x, y in [(a, b), (b, a)]:
        for check in (are_siblings, are_cousins, are_avuncular):
            assert check(x, y, PARENTS) is (check is expected)

        assert are_close_relatives(x, y, PARENTS) is (
            expected is not None
        )


@pytest.mark.parametrize("a,b,cap,expected", [
    (3, 4, 4, True),    # Siblings
    (3, 5, 4, True),    # Cousins
    (2, 3, 4, True),    # Aunt/uncle
    (4, 6, 4, False),   # Protected exit
    (2, 3, 3, False),   # At maximum degree
    (2, 4, 2, False),   # Above maximum degree
    (0, 4, 4, False),   # Root and grandchild
    (3, 3, 4, False),   # Self-loop
    (3, 99, 4, False),  # Missing room
    (7, 8, 4, False),   # Distant relatives
])
def test_eligibility(tree, a, b, cap, expected):
    for x, y in [(a, b), (b, a)]:
        assert is_eligible_hallway(
            tree, x, y, PARENTS, 6, cap
        ) is expected


def test_added_hallway_uses_original_ancestry(tree):
    parents = build_parent_map(tree, 0)

    assert is_eligible_hallway(tree, 3, 4, parents, 6)

    tree.add_hallway(3, 4)

    assert not is_eligible_hallway(tree, 4, 3, parents, 6)
    assert is_eligible_hallway(tree, 3, 5, parents, 6)

    assert parents == PARENTS

def test_degree_limit_after_adding_hallway(tree):
    assert tree.get_degree(2) == 3

    assert is_eligible_hallway(tree, 2, 3, PARENTS, 6)
    assert is_eligible_hallway(tree, 2, 4, PARENTS, 6)

    tree.add_hallway(2, 3)
    
    assert tree.get_degree(2) == 4
    assert not is_eligible_hallway(tree, 2, 4, PARENTS, 6)