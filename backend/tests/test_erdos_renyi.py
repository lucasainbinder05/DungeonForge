import random
from math import comb

import pytest

from app.algorithms.traversal import connected_components, is_connected
from app.generators.erdos_renyi import generate_erdos_renyi


@pytest.mark.parametrize("n", [0, 1, 8])
def test_zero_probability_retains_every_room(n):
    dungeon = generate_erdos_renyi(n, 0, seed=42)
    assert dungeon.room_count() == n
    assert dungeon.hallway_count() == 0
    assert connected_components(dungeon) == [{i} for i in range(n)]


def test_complete_graph_allows_degree_above_four():
    dungeon = generate_erdos_renyi(8, 1, seed=42)
    assert dungeon.hallway_count() == comb(8, 2)
    assert is_connected(dungeon)
    for i in range(8):
        assert dungeon.get_neighbors(i) == set(range(8)) - {i}


def test_known_seed_and_pair_order():
    dungeon = generate_erdos_renyi(5, 0.4, seed=42)
    assert dungeon.adjacency == {
        0: {2, 3, 4}, 1: set(), 2: {0, 3}, 3: {0, 2, 4}, 4: {0, 3}
    }
    assert not is_connected(dungeon)


def test_replay_returns_independent_dungeons():
    first = generate_erdos_renyi(20, 0.25, seed=0)
    second = generate_erdos_renyi(20, 0.25, seed=0)
    assert first.adjacency == second.adjacency
    first.add_room(20)
    assert second.room_count() == 20


def test_global_random_state_unchanged():
    before = random.getstate()
    generate_erdos_renyi(10, 0.5, seed=42)
    assert random.getstate() == before


def test_one_strict_trial_per_pair(monkeypatch):
    # Pairs (0,1), (0,2), (1,2). Equality with p must not add an edge.
    draws = iter([0.0, 0.5, 0.9])
    monkeypatch.setattr(random.Random, "random", lambda self: next(draws))
    dungeon = generate_erdos_renyi(3, 0.5)
    assert dungeon.adjacency == {0: {1}, 1: {0}, 2: set()}
    assert list(draws) == []


@pytest.mark.parametrize("p", [-0.1, 1.1, float("nan"), float("inf")])
def test_invalid_probability(p):
    with pytest.raises(ValueError):
        generate_erdos_renyi(3, p)


def test_negative_room_count():
    with pytest.raises(ValueError):
        generate_erdos_renyi(-1, 0.5)


@pytest.mark.parametrize("n,p", [(2.5, 0.5), (True, 0.5), (4, "0.5"), (4, False)])
def test_invalid_types(n, p):
    with pytest.raises(TypeError):
        generate_erdos_renyi(n, p)
