import pytest

from app.algorithms.traversal import bfs, connected_components, dfs, is_connected
from app.models.dungeon import Dungeon


def make_dungeon(rooms, hallways=()):
    dungeon = Dungeon()
    for room in rooms:
        dungeon.add_room(room)
    for a, b in hallways:
        dungeon.add_hallway(a, b)
    return dungeon


@pytest.fixture
def cycle():
    # Two branches meet at room 40. Room 50 is a leaf off 20.
    return make_dungeon(
        [50, 40, 30, 20, 10],
        [(10, 30), (10, 20), (30, 40), (20, 40), (20, 50)],
    )


def test_bfs_visits_by_distance(cycle):
    assert bfs(cycle, 10) == [10, 20, 30, 40, 50]


def test_dfs_explores_before_backtracking(cycle):
    assert dfs(cycle, 10) == [10, 20, 40, 30, 50]


def test_connected_cycle(cycle):
    assert is_connected(cycle)
    assert connected_components(cycle) == [{10, 20, 30, 40, 50}]


def test_empty_dungeon():
    dungeon = Dungeon()
    assert not is_connected(dungeon)
    assert connected_components(dungeon) == []


def test_single_room():
    dungeon = make_dungeon([0])
    assert is_connected(dungeon)
    assert connected_components(dungeon) == [{0}]
    assert bfs(dungeon, 0) == dfs(dungeon, 0) == [0]


def test_disconnected_with_isolated_room():
    dungeon = make_dungeon([90, 17, 5, 12, 2], [(17, 12), (90, 2)])
    assert not is_connected(dungeon)
    assert connected_components(dungeon) == [{2, 90}, {5}, {12, 17}]


@pytest.mark.parametrize("walk", [bfs, dfs])
def test_missing_start(walk, cycle):
    with pytest.raises(ValueError, match="Room 99 does not exist"):
        walk(cycle, 99)


@pytest.mark.parametrize("walk", [bfs, dfs])
def test_stays_in_start_component(walk):
    dungeon = make_dungeon([0, 1, 2, 3], [(0, 1), (2, 3)])
    assert walk(dungeon, 3) == [3, 2]


@pytest.mark.parametrize("walk", [bfs, dfs])
def test_long_corridor(walk):
    dungeon = make_dungeon(range(5000), ((i, i + 1) for i in range(4999)))
    assert walk(dungeon, 0) == list(range(5000))


def test_queries_preserve_graph(cycle):
    before = {room: cycle.get_neighbors(room) for room in cycle.adjacency}
    bfs(cycle, 30)
    dfs(cycle, 20)
    is_connected(cycle)
    connected_components(cycle)
    assert cycle.adjacency == before


def test_connectivity_updates_after_bridge():
    dungeon = make_dungeon([0, 1, 2, 3], [(0, 1), (2, 3)])
    assert not is_connected(dungeon)
    dungeon.add_hallway(1, 2)
    assert is_connected(dungeon)
    assert connected_components(dungeon) == [{0, 1, 2, 3}]
