import networkx as nx
import pytest
from fastapi.testclient import TestClient

from app.algorithms.room_roles import classify_rooms
from app.main import app

client = TestClient(app)
url = "/api/v1/dungeons"


@pytest.mark.parametrize("n", [2, 3, 5, 12, 30, 50])
@pytest.mark.parametrize("difficulty", ["easy", "normal", "hard"])
def test_access_without_keys(n, difficulty):
    response = client.post(url, json={"rooms": n, "seed": 13, "difficulty": difficulty})
    assert response.status_code == 200, response.text
    d = response.json()
    roles = {int(k): v for k, v in d["room_roles"].items()}
    pairs = {int(k): v for k, v in d["key_pairs"].items()}
    assert set(roles) == set(d["rooms"])
    assert roles[d["entrance"]] == "entrance"
    assert roles[d["exit_room"]] == "boss"
    assert set(pairs) == {v for v in roles if roles[v] == "key_mob"}
    assert set(pairs.values()) == {v for v in roles if roles[v] == "locked_reward"}
    assert len(set(pairs.values())) == len(pairs)
    graph = nx.Graph(d["hallways"])
    graph.remove_nodes_from(pairs.values())
    assert nx.is_connected(graph)
    assert nx.is_path(graph, d["shortest_path"])
    if difficulty == "easy":
        assert "elite" not in roles.values()


def test_replay_and_difficulty_preserve_geometry():
    def draw(level):
        return client.post(url, json={"seed": 13, "difficulty": level}).json()
    easy, normal, hard = map(draw, ("easy", "normal", "hard"))
    assert hard == draw("hard")
    for field in ("hallways", "positions", "shortest_path", "key_pairs"):
        assert easy[field] == normal[field] == hard[field]
    assert normal["key_pairs"]
    assert 0 < list(normal["room_roles"].values()).count("elite") < list(hard["room_roles"].values()).count("elite")


def test_path_has_no_optional_locks():
    g = nx.path_graph(30)
    roles, pairs = classify_rooms(g, list(g), 17, "hard")
    assert not pairs and "locked_reward" not in roles.values()


def test_invalid_difficulty():
    assert client.post(url, json={"difficulty": "extreme"}).status_code == 422


def test_rest_stops_are_spaced_on_open_path():
    graph = nx.path_graph(30)
    roles, _ = classify_rooms(graph, list(graph), 13, "normal")
    first, second = [v for v in roles if roles[v] == "rest"]
    assert second - first > 1
