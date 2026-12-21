import networkx as nx
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.generators.playable import connect_branches, fits_routes, route_rooms
from app.algorithms.relaxation import RelaxationLevel
from app.algorithms.relationships import build_parent_map
from app.models.dungeon import Dungeon
from app.models.search_stats import SearchStats


def test_one_link_repairs_two_loops():
    tree = Dungeon()
    for v in range(12):
        tree.add_room(v)
    for a, b in [
        (0, 1),
        (1, 2),
        (2, 3),
        (1, 4),
        (4, 5),
        (5, 6),
        (6, 7),
        (2, 8),
        (8, 9),
        (9, 10),
        (10, 11),
    ]:
        tree.add_hallway(a, b)
    parents = build_parent_map(tree, 0)
    tree.add_hallway(4, 7)
    tree.add_hallway(8, 11)
    before = nx.Graph(tree.adjacency)
    assert not fits_routes(before, 0, 3)
    assert connect_branches(
        tree, parents, 0, 3, 4, RelaxationLevel.RELAXED, SearchStats()
    )
    after = nx.Graph(tree.adjacency)
    assert len(after.edges) == len(before.edges) + 1
    u, v = next(iter(nx.difference(after, before).edges))
    assert min(u, v) in range(4, 8) and max(u, v) in range(8, 12)
    assert fits_routes(after, 0, 3)


def test_shared_anchor_is_still_a_detour():
    g = nx.path_graph(3)
    nx.add_cycle(g, [1, 3, 4])
    assert fits_routes(g, 0, 2)
    nx.add_cycle(g, [1, 5, 6])
    g.add_edge(4, 5)
    assert route_rooms(g, 0, 2) == {0, 1, 2}
    assert not fits_routes(g, 0, 2)


@pytest.mark.parametrize(
    "n,cap,probability", [(2, 2, 0), (30, 4, 0.25), (50, 3, 1), (50, 4, 1)]
)
def test_live_layout(n, cap, probability):
    client = TestClient(app)
    payload = dict(rooms=n, seed=13, max_degree=cap, hallway_probability=probability)
    response = client.post("/api/v1/dungeons", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    g = nx.Graph()
    g.add_edges_from(data["hallways"])
    s, t = data["entrance"], data["exit_room"]
    assert g.degree[s] == g.degree[t] == 1
    assert fits_routes(g, s, t)
    assert nx.check_planarity(g)[0]
    points = {int(k): tuple(v) for k, v in data["positions"].items()}
    check_drawing(g, points)


def check_drawing(graph, points):
    from itertools import combinations

    def orient(a, b, c):
        x, y = points[a]
        u, v = points[b]
        p, q = points[c]
        return (u-x)*(q-y) - (v-y)*(p-x)

    assert set(points) == set(graph)
    assert len(set(points.values())) == len(graph)
    for a, b in graph.edges:
        for c in set(graph) - {a, b}:
            if orient(a, b, c) == 0:
                assert not all(min(x, y) <= z <= max(x, y)
                               for x, y, z in zip(points[a], points[b], points[c]))
    for (a, b), (c, d) in combinations(graph.edges, 2):
        if len({a, b, c, d}) == 4:
            assert not (orient(a, b, c) * orient(a, b, d) < 0 and
                        orient(c, d, a) * orient(c, d, b) < 0)


def test_planar_drawing_on_small_graphs():
    from app.algorithms.floorplan import floorplan
    for graph in nx.graph_atlas_g():
        if len(graph) >= 2 and nx.is_connected(graph) and nx.check_planarity(graph)[0]:
            check_drawing(graph, floorplan(graph))


def test_reject_nonplanar_input():
    from app.algorithms.floorplan import floorplan
    from app.algorithms.validation import DungeonValidationError
    with pytest.raises(DungeonValidationError):
        floorplan(nx.complete_bipartite_graph(3, 3))
