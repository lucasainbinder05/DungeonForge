import random

import pytest

from app.algorithms.traversal import is_connected
from app.generators.spanning_tree import generate_spanning_tree


def test_empty():
    dungeon = generate_spanning_tree(0)
    assert dungeon.room_count() == dungeon.hallway_count() == 0


@pytest.mark.parametrize("n", [1, 2, 5, 20, 1000])
@pytest.mark.parametrize("cap", [2, 3, 4])
def test_tree_invariants(n, cap):
    for seed in (0, 42, 99):
        graph = generate_spanning_tree(n, seed=seed, max_degree=cap)
        assert set(graph.adjacency) == set(range(n))
        assert is_connected(graph)
        assert graph.hallway_count() == n - 1  # With connectivity, proves acyclicity.
        degrees = [graph.get_degree(i) for i in range(n)]
        assert max(degrees) <= cap
        if cap == 2 and n > 1:
            assert degrees.count(1) == 2


def test_default_cap_and_replay():
    first = generate_spanning_tree(200, seed=42)
    second = generate_spanning_tree(200, seed=42, max_degree=4)
    assert first.adjacency == second.adjacency
    assert max(map(len, first.adjacency.values())) == 4
    first.add_room(200)
    assert second.room_count() == 200


def test_seed_changes_layout():
    layouts = [generate_spanning_tree(20, seed=i).adjacency for i in range(3)]
    assert any(layout != layouts[0] for layout in layouts[1:])


def test_local_rng():
    before = random.getstate()
    generate_spanning_tree(50, seed=42)
    assert random.getstate() == before


@pytest.mark.parametrize("n,cap,error", [
    (-1, 4, ValueError), (3, 1, ValueError), (10, 0, ValueError),
    (True, 4, TypeError), (3.5, 4, TypeError),
    (3, False, TypeError), (3, 2.5, TypeError),
])
def test_invalid_input(n, cap, error):
    with pytest.raises(error):
        generate_spanning_tree(n, max_degree=cap)
