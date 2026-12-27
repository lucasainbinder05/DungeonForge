from collections import Counter

import networkx as nx
import pytest
from fastapi.testclient import TestClient

from app.algorithms.insights import cut_impacts
from app.main import app
from app.models.dungeon import Dungeon


def as_dungeon(graph):
    d = Dungeon()
    for v in graph:
        d.add_room(v)
    for edge in graph.edges:
        d.add_hallway(*edge)
    return d


def test_all_small_connected_graphs():
    # Compare DFS output with actual removals, including the root special case.
    for g in nx.graph_atlas_g():
        if not len(g) or not nx.is_connected(g):
            continue
        cuts = cut_impacts(as_dungeon(g), 0, len(g) - 1)
        assert {c.room for c in cuts} == set(nx.articulation_points(g))
        for c in cuts:
            if c.room != 0:
                reduced = g.copy()
                reduced.remove_node(c.room)
                lost = set(reduced) - nx.node_connected_component(reduced, 0)
                assert c.isolated == sorted(lost)
                assert c.blocks_exit == (len(g) - 1 in lost)


@pytest.mark.parametrize("rooms,degree,p", [(2, 2, 0), (12, 2, 1), (30, 4, .25), (50, 4, 1)])
def test_dashboard(rooms, degree, p):
    payload = dict(seed=13, rooms=rooms, max_degree=degree, hallway_probability=p)
    with TestClient(app) as client:
        response = client.post("/api/v1/dungeons", json=payload)
    assert response.status_code == 200, response.text
    d = response.json()
    g = nx.Graph(d["hallways"])
    stats = d["insights"]
    assert stats["average_distance"] == pytest.approx(nx.average_shortest_path_length(g))
    assert stats["diameter"] == nx.diameter(g)
    assert stats["degrees"] == dict(Counter(str(v) for _, v in g.degree))
    assert {c["room"] for c in stats["cuts"]} == set(nx.articulation_points(g))
    assert float(response.headers["server-timing"].split("dur=")[1]) >= 0
    assert 0 <= d["run"]["budget_hits"] <= d["attempts"]
