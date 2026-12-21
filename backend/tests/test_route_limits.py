import networkx as nx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.algorithms.floorplan import floorplan
from app.generators.playable import (
    fits_routes, generate_dungeon, minimum_route_rooms, side_room_limit,
)


@pytest.mark.parametrize("n,minimum,limit", [
    (2, 2, 3), (5, 3, 3), (15, 3, 3), (16, 4, 3), (30, 6, 3),
    (39, 8, 3), (40, 8, 4), (41, 9, 4), (50, 10, 5), (100, 20, 10),
])
def test_scaling(n, minimum, limit):
    assert minimum_route_rooms(n) == minimum
    assert side_room_limit(n) == limit


def test_five_room_side_loop():
    graph = nx.path_graph(3)
    nx.add_cycle(graph, [1, 3, 4])
    assert fits_routes(graph, 0, 2)
    assert len(nx.shortest_path(graph, 0, 2)) == 3


def test_shortcut_crossing_the_minimum():
    graph = nx.path_graph(50)
    graph.add_edge(1, 42)
    assert len(nx.shortest_path(graph, 0, 49)) == 10
    assert fits_routes(graph, 0, 49)
    graph.add_edge(1, 43)
    assert len(nx.shortest_path(graph, 0, 49)) == 9
    assert not fits_routes(graph, 0, 49)


@pytest.mark.parametrize("size,allowed", [(5, True), (6, False)])
def test_single_junction_limit(size, allowed):
    graph = nx.path_graph(50 - size)
    nx.add_cycle(graph, [1, *range(50 - size, 50)])
    assert fits_routes(graph, 0, 49 - size) is allowed


def test_api_size_limit():
    response = TestClient(app).post("/api/v1/dungeons", json={"rooms": 51})
    assert response.status_code == 422


@pytest.mark.parametrize("p", [0.0, 0.25, 1.0])
def test_finished_route_after_optional_hallways(p):
    body = {"rooms": 50, "seed": 13, "hallway_probability": p}
    response = TestClient(app).post("/api/v1/dungeons", json=body)
    assert response.status_code == 200, response.text
    data = response.json()
    graph = nx.Graph()
    graph.add_edges_from(data["hallways"])
    route = nx.shortest_path(graph, data["entrance"], data["exit_room"])
    assert len(route) == len(data["shortest_path"]) >= 10
    assert data["metrics"]["final_steps"] == len(route) - 1


def test_large_layout_remains_available_for_offline_experiments():
    result = generate_dungeon(100, seed=13, hallway_probability=1)
    graph = nx.Graph(result.dungeon.adjacency)
    positions = floorplan(graph)
    assert len(positions) == len(set(positions.values())) == 100
