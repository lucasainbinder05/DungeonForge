import random
from unittest.mock import Mock
import pytest
from app.algorithms.endpoints import select_endpoints, select_exit
from app.algorithms.traversal import shortest_path_distances
from app.models.dungeon import Dungeon
from app.generators.spanning_tree import generate_spanning_tree

def make_graph(rooms, edges=()):
    dungeon = Dungeon()

    for room in rooms:
        dungeon.add_room(room)

    for a, b in edges:
        dungeon.add_hallway(a, b)

    return dungeon

def test_depth_beats_room_id():
    dungeon = make_graph(
        [0, 99, 1, 2],
        [(0, 99), (0, 1), (1, 2)]
    )
    
    assert shortest_path_distances(dungeon, 0) == {
        0: 0,
        99: 1,
        1: 1,
        2: 2
    }
    assert select_exit(dungeon, 0, random.Random(42)) == 2


def test_tied_leaves():
    dungeon = make_graph(
        range(5),
        [(0, 1), (0, 2), (1, 4), (1, 3)]
    )

    rng = Mock(spec=random.Random)
    rng.choice.return_value = 4

    assert select_exit(dungeon, 0, rng) == 4
    rng.choice.assert_called_once_with([3, 4])

def test_replay():
    dungeon = make_graph(
        range(5),
        [(0, i) for i in range(1, 5)]
    )

    assert select_endpoints(dungeon, seed=42) == select_endpoints(
        dungeon, seed=42
    )

def test_two_rooms():
    dungeon = make_graph([7, 12], [(7, 12)])

    assert set(select_endpoints(dungeon, seed=0)) == {7, 12}


def test_disconnected():
    dungeon = make_graph(
        range(4),
        [(0, 1), (1, 2), (2, 0)]
    )

    with pytest.raises(ValueError, match="connected"):
        select_endpoints(dungeon)


def test_no_leaves():
    dungeon = make_graph(
        range(3),
        [(0, 1), (1, 2), (2, 0)]
    )

    with pytest.raises(ValueError, match="No eligible leaves"):
        select_exit(dungeon, 0, random.Random(42))


@pytest.mark.parametrize("n", [0, 1])
def test_too_small(n):
    with pytest.raises(ValueError, match="at least two"):
        select_endpoints(make_graph(range(n)))

@pytest.mark.parametrize("n", [10, 50, 100, 500])
def test_generated_tree_endpoints(n):

    tree = generate_spanning_tree(n, seed=42)

    entrance, exit_room = select_endpoints(tree, seed=42)

    distances = shortest_path_distances(tree, entrance)

    assert entrance != exit_room
    assert tree.get_degree(exit_room) == 1
    assert distances[exit_room] == max(distances.values())
