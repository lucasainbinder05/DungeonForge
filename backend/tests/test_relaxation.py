import pytest

from app.algorithms.eligibility import is_eligible_hallway
from app.algorithms.relaxation import (
    RelaxationLevel,
    bounded_tree_distance,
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
    8: 5,
    9: 7
}


@pytest.fixture
def tree():
    dungeon = Dungeon()

    for room, parent in PARENTS.items():
        dungeon.add_room(room)

        if parent is not None:
            dungeon.add_hallway(parent, room)

    return dungeon


@pytest.mark.parametrize("a,b,limit,expected", [
    (4, 4, 0, 0),
    (0, 9, 4, 4),
    (8, 4, 4, None),
    (8, 4, 5, 5),
    (7, 8, 6, 6),
    (9, 8, 6, None),
])
def test_distance(a, b, limit, expected):
    assert bounded_tree_distance(a, b, PARENTS, limit) == expected
    assert bounded_tree_distance(b, a, PARENTS, limit) == expected


@pytest.mark.parametrize("a,b,limit", [
    (99, 0, 6),
    (0, 99, 6),
    (0, 1, -1),
])
def test_invalid_distance(a, b, limit):
    with pytest.raises(ValueError):
        bounded_tree_distance(a, b, PARENTS, limit)


@pytest.mark.parametrize("a,b,allowed", [
    (4, 5, [True, True, True]),
    (4, 9, [False, True, True]),
    (4, 8, [False, False, True]),
    (8, 9, [False, False, False]),
])
def test_levels(tree, a, b, allowed):
    assert [
        is_eligible_hallway(
            tree, a, b, PARENTS, 6, level=level
        )
        for level in RelaxationLevel
    ] == allowed


@pytest.mark.parametrize("level", list(RelaxationLevel))
def test_hard_constraints(tree, level):
    invalid_pairs = [
        (4, 6),   # Protected exit
        (4, 4),   # Self-loop
        (1, 4),   # Existing hallway
        (4, 99),  # Missing room
        (1, 5),   # Maximum degree reached
    ]

    for a, b in invalid_pairs:
        assert not is_eligible_hallway(
            tree, a, b, PARENTS, 6,
            max_degree=3,
            level=level
        )


def test_shortcut_does_not_change_ancestry(tree):
    tree.add_hallway(4, 5)

    assert not is_eligible_hallway(
        tree, 4, 8, PARENTS, 6,
        level=RelaxationLevel.EXTENDED
    )