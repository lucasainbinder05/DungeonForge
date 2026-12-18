import pytest
from app.models.dungeon import Dungeon

@pytest.fixture
def dungeon() -> Dungeon:
    """Create a dungeon with five rooms and four hallways."""
    dungeon = Dungeon()

    for room_id in range(5):
        dungeon.add_room(room_id)

    dungeon.add_hallway(0, 1)
    dungeon.add_hallway(0, 2)
    dungeon.add_hallway(1, 3)
    dungeon.add_hallway(2, 3)

    return dungeon


def test_empty_dungeon():
    """Verify that a new dungeon contains no rooms or hallways."""
    dungeon = Dungeon()

    assert dungeon.room_count() == 0
    assert dungeon.hallway_count() == 0

def test_add_room():
    dungeon = Dungeon()
    dungeon.add_room(0)

    assert dungeon.room_count() == 1
    assert dungeon.get_neighbors(0) == set()

def test_duplicate_room(dungeon):
    with pytest.raises(ValueError):
        dungeon.add_room(0)

def test_add_hallway():
    dungeon = Dungeon()
    dungeon.add_room(0)
    dungeon.add_room(1)
    dungeon.add_hallway(0, 1)

    assert dungeon.get_neighbors(0) == {1}
    assert dungeon.get_neighbors(1) == {0}
    assert dungeon.hallway_count() == 1


@pytest.mark.parametrize("room_a, room_b", [
    (0, 1),
    (1, 0),
])


def test_duplicate_hallway(dungeon, room_a, room_b):
    with pytest.raises(ValueError):
        dungeon.add_hallway(room_a, room_b)

def test_self_loop(dungeon):
    with pytest.raises(ValueError):
        dungeon.add_hallway(0, 0)


@pytest.mark.parametrize("room_a, room_b", [
    (0, 99),
    (99, 0),
    (98, 99),
])


def test_missing_room_hallway(dungeon, room_a, room_b):
    with pytest.raises(ValueError):
        dungeon.add_hallway(room_a, room_b)

def test_get_neighbors(dungeon):
    assert dungeon.get_neighbors(0) == {1, 2}
    assert dungeon.get_neighbors(3) == {1, 2}


def test_missing_room_neighbors(dungeon):
    with pytest.raises(ValueError):
        dungeon.get_neighbors(99)


def test_neighbor_copy_independence(dungeon):
    neighbors = dungeon.get_neighbors(0)
    neighbors.add(99)
    neighbors.remove(1)

    assert dungeon.get_neighbors(0) == {1, 2}


def test_get_degree(dungeon):
    assert dungeon.get_degree(0) == 2
    assert dungeon.get_degree(3) == 2


def test_missing_room_degree(dungeon):
    with pytest.raises(ValueError):
        dungeon.get_degree(99)


def test_isolated_room(dungeon):
    assert dungeon.get_degree(4) == 0
    assert dungeon.get_neighbors(4) == set()


def test_room_count(dungeon):
    assert dungeon.room_count() == 5


def test_hallway_count(dungeon):
    assert dungeon.hallway_count() == 4


def test_nonconsecutive_room_ids():
    dungeon = Dungeon()

    for room_id in [10, 50, 100]:
        dungeon.add_room(room_id)

    dungeon.add_hallway(10, 50)
    dungeon.add_hallway(50, 100)

    assert dungeon.room_count() == 3
    assert dungeon.hallway_count() == 2
    assert dungeon.get_degree(50) == 2


def test_handshaking_lemma(dungeon):
    degree_sum = sum(
        dungeon.get_degree(room_id)
        for room_id in dungeon.adjacency
    )

    assert degree_sum == 2 * dungeon.hallway_count()