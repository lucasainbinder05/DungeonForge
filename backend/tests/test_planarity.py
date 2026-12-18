from copy import deepcopy
from itertools import combinations, product

import pytest

from app.algorithms.planarity import(
    is_planar,
    preserves_planarity,
    to_networkx,
)

from app.generators.spanning_tree import generate_spanning_tree

from app.models.dungeon import Dungeon

def make_dungeon(n, edges):
    """Construct a dungeon from a specified collection of edges."""

    dungeon = Dungeon()

    for room in range(n):
        dungeon.add_room(room)

    for a, b in edges:
        dungeon.add_hallway(a, b)

    return dungeon

def test_conversion_keeps_isolated_rooms():
    graph = to_networkx(make_dungeon(3, [(0,1)]))

    assert set(graph) == {0, 1, 2}
    assert graph.has_edge(0, 1)
    assert graph.number_of_edges() == 1

@pytest.mark.parametrize("n,edges,expected", [
    (4, list(combinations(range(4), 2)), True),
    (5, list(combinations(range(5), 2)), False),
    (6, list(product(range(3), range(3, 6))), False),
], ids=["K4", "K5", "K3_3"])
def test_last_edge(n, edges, expected):
    dungeon = make_dungeon(n, edges[:-1])

    a, b = edges[-1]

    before = deepcopy(dungeon.adjacency)

    assert is_planar(dungeon)

    assert preserves_planarity(dungeon, a, b) is expected
    
    assert dungeon.adjacency == before

    dungeon.add_hallway(a, b)

    assert is_planar(dungeon) is expected

@pytest.mark.parametrize("a,b", [
    (0, 99),
    (99, 0),
])
def test_missing_room(a, b):
    with pytest.raises(ValueError, match="Room 99"):
        preserves_planarity(make_dungeon(1, []), a, b)

@pytest.mark.parametrize("n", [10, 50, 100, 500])
def test_generated_tree_is_planar(n):
    tree = generate_spanning_tree(n, seed=42)

    assert is_planar(tree)