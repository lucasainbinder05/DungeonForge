import random
from copy import deepcopy

import pytest

from app.algorithms.backtracking import (
    SearchBudgetExceeded, required_level, solve_dead_ends,
)
from app.algorithms.dead_ends import find_dead_ends
from app.algorithms.endpoints import select_endpoints
from app.algorithms.planarity import is_planar
from app.algorithms.relationships import build_parent_map
from app.algorithms.relaxation import RelaxationLevel
from app.generators.spanning_tree import generate_spanning_tree
from app.models.dungeon import Dungeon
from app.models.search_stats import SearchStats


def setup_tree(seed):
    d = generate_spanning_tree(20, seed=seed)
    start, end = select_endpoints(d, seed=seed)
    return d, build_parent_map(d, start), start, end


@pytest.mark.parametrize("limits", [{"max_nodes": 2}, {"max_depth": 1}])
def test_limit_restores_tree(limits):
    d, parents, start, end = setup_tree(17)
    before = deepcopy(d.adjacency)
    stats = SearchStats()
    with pytest.raises(SearchBudgetExceeded):
        solve_dead_ends(d, parents, start, end, random.Random(17),
                        stats=stats, **limits)
    assert stats.budget_exhausted
    assert stats.backtracks >= 2
    assert d.adjacency == before


def test_local_relaxation():
    d, parents, start, end = setup_tree(18)
    before = deepcopy(d.adjacency)
    assert not solve_dead_ends(d, parents, start, end, random.Random(18))
    assert d.adjacency == before

    stats = SearchStats()
    assert solve_dead_ends(d, parents, start, end, random.Random(18),
                           level=RelaxationLevel.RELAXED, stats=stats)
    assert stats.extended_edges > 0
    assert stats.relaxed_edges == 0
    assert not find_dead_ends(d, start, end)
    assert is_planar(d)
    assert d.get_degree(end) == 1
    assert max(map(len, d.adjacency.values())) <= 4


@pytest.mark.parametrize("a,b,expected", [
    (3, 4, RelaxationLevel.STRICT),
    (0, 8, RelaxationLevel.EXTENDED),
    (4, 8, RelaxationLevel.RELAXED),
])
def test_required_level(a, b, expected):
    parents = {
        0: None,
        1: 0,
        2: 0,
        3: 1,
        4: 1,
        5: 2,
        8: 5
    }

    assert required_level(a, b, parents) is expected
    assert required_level(b, a, parents) is expected


def test_strict_candidate_first(monkeypatch):
    parents = {
        0: None,
        1: 0,
        2: 1,
        3: 1,
        4: 1
    }

    d = Dungeon()

    for room, parent in parents.items():
        d.add_room(room)

        if parent is not None:
            d.add_hallway(parent, room)

    def select(*args):
        return None if d.hallway_count() > 4 else (2, [0, 3])

    monkeypatch.setattr(
        "app.algorithms.backtracking.select_most_constrained",
        select
    )

    assert solve_dead_ends(
        d,
        parents,
        0,
        4,
        random.Random(1),
        level=RelaxationLevel.RELAXED
    )

    assert d.get_neighbors(2) == {1, 3}