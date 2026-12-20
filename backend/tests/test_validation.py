from copy import deepcopy
from itertools import product

import pytest

from app.algorithms.validation import DungeonValidationError, validate_dungeon
from app.generators import pipeline
from app.models.dungeon import Dungeon


def make_graph(n, edges):
    d = Dungeon()
    for room in range(n):
        d.add_room(room)
    for a, b in edges:
        d.add_hallway(a, b)
    return d


@pytest.fixture
def path():
    return make_graph(5, [(0, 1), (1, 2), (2, 3), (3, 4)])


PARENTS = {0: None, 1: 0, 2: 1, 3: 2, 4: 3}


def check(d, parents=PARENTS, **changes):
    args = dict(entrance=0, exit_room=4, expected_rooms=5, max_degree=4)
    validate_dungeon(d, parents=parents, **(args | changes))


def test_valid_path_and_shortcut(path):
    check(path)
    path.add_hallway(0, 3)  # A shortcut changes the final distances.
    before = deepcopy(path.adjacency)
    check(path)
    assert path.adjacency == before


@pytest.mark.parametrize("kwargs", [
    {"entrance": 8}, {"exit_room": 8}, {"exit_room": 0}, {"expected_rooms": 6},
])
def test_bad_metadata(path, kwargs):
    with pytest.raises(DungeonValidationError):
        check(path, **kwargs)


@pytest.mark.parametrize("target,reason", [
    (0, "Self-loop"), (2, "Asymmetric"), (99, "Unknown neighbor"),
])
def test_corrupt_adjacency(path, target, reason):
    path.adjacency[0].add(target)
    with pytest.raises(DungeonValidationError, match=reason):
        check(path)


def test_disconnected(path):
    path.remove_hallway(1, 2)
    with pytest.raises(DungeonValidationError, match="Disconnected"):
        check(path)


def test_degree_cap(path):
    path.add_hallway(0, 2)
    with pytest.raises(DungeonValidationError, match="degree cap"):
        check(path, max_degree=2)


def test_ordinary_leaf(path):
    path.remove_hallway(1, 2)
    path.add_hallway(0, 2)
    with pytest.raises(DungeonValidationError, match="Ordinary dead end"):
        check(path)


def test_missing_original_edge_despite_connectivity(path):
    path.add_hallway(0, 2)
    path.add_hallway(1, 3)
    path.remove_hallway(1, 2)
    with pytest.raises(DungeonValidationError, match="Missing original"):
        check(path)


def test_nonplanar_with_leaf_exit():
    d = make_graph(7, [*product(range(3), range(3, 6)), (5, 6)])
    parents = {0: None, 3: 0, 1: 3, 4: 1, 2: 4, 5: 2, 6: 5}
    with pytest.raises(DungeonValidationError, match="Nonplanar"):
        check(d, parents, exit_room=6, expected_rooms=7)


@pytest.mark.parametrize("changes", [{0: 1}, {2: None}, {2: 3}, {3: 9}])
def test_bad_parents(path, changes):
    with pytest.raises(DungeonValidationError):
        check(path, PARENTS | changes)


def test_exit_was_shallow(path):
    path.add_hallway(0, 3)
    with pytest.raises(DungeonValidationError, match="deepest"):
        check(path, {0: None, 3: 0, 2: 3, 1: 2, 4: 3})


def test_pipeline_rejects_corruption_after_optional_pass(monkeypatch):
    def corrupt(tree, *args, **kwargs):
        tree.adjacency[0].add(0)
        return []

    monkeypatch.setattr(pipeline, "add_optional_hallways", corrupt)
    with pytest.raises(DungeonValidationError, match="Self-loop"):
        pipeline.generate_dungeon(20, seed=17, hallway_probability=1)


def test_shortcut_can_make_another_room_farther_than_exit():
    d = make_graph(7, [(i, i + 1) for i in range(6)])
    parents = {0: None, **{i: i - 1 for i in range(1, 7)}}
    d.add_hallway(0, 5)  # Exit 6 is now two steps away, room 3 is three.
    check(d, parents, exit_room=6, expected_rooms=7)

def test_exit_degree(path):
    path.add_hallway(2, 4)

    with pytest.raises(
        DungeonValidationError,
        match="Exit must have degree one"
    ):
        check(path)