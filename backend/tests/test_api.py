import networkx as nx
import pytest

from fastapi.testclient import TestClient

from app import main
from app.generators.pipeline import GenerationFailed
from app.models.search_stats import SearchStats


client = TestClient(main.app)
URL = "/api/v1/dungeons"


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_request_defaults():
    request = main.DungeonRequest()
    assert (request.rooms, request.max_degree, request.hallway_probability) == (30, 4, 0.25)
    assert request.seed is None and request.level == "relaxed"


def test_default_dungeon_and_replay():
    response = client.post(URL, json={})
    assert response.status_code == 200, response.text
    data = response.json()
    assert len(data["rooms"]) == 30
    graph = nx.Graph()
    graph.add_nodes_from(data["rooms"])
    graph.add_edges_from(data["hallways"])
    assert nx.is_connected(graph) and nx.check_planarity(graph)[0]
    assert graph.number_of_edges() == len(data["hallways"]) == data["metrics"]["hallways"]
    start, end = data["entrance"], data["exit_room"]
    assert graph.degree[end] == 1
    path = data["shortest_path"]
    assert (path[0], path[-1]) == (start, end)
    assert nx.is_path(graph, path)
    assert len(path) - 1 == data["metrics"]["final_steps"] == nx.shortest_path_length(graph, start, end)
    replay = client.post(URL, json={"seed": data["seed"]}).json()
    # Replaying a successful seed can skip earlier failed attempts.
    for key in ("seed", "entrance", "exit_room", "rooms", "hallways", "shortest_path", "metrics"):
        assert data[key] == replay[key]


@pytest.mark.parametrize("payload", [
    {"rooms": 1}, {"rooms": 101}, {"rooms": True}, {"max_degree": 5},
    {"hallway_probability": -0.1}, {"hallway_probability": 1.1},
    {"level": "unknown"}, {"seed": -1}, {"seed": 2**53}, {"roms": 20},
])
def test_invalid_request(payload):
    assert client.post(URL, json=payload).status_code == 422


def test_budget_failure(monkeypatch):
    def fail(*args, **kwargs):
        raise GenerationFailed([SearchStats()])

    monkeypatch.setattr(main, "generate_dungeon", fail)
    response = client.post(URL, json={"rooms": 20})
    assert response.status_code == 409
    assert response.json()["detail"]["attempts"] == 1

def test_minimum_dungeon():

    response = client.post(
        URL,
        json={
            "rooms": 2,
            "seed": 17,
            "level": "strict"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["rooms"]) == 2

    assert len(data["hallways"]) == 1

    assert data["entrance"] != data["exit_room"]

    assert data["metrics"]["final_steps"] == 1

