"""Run from backend with python -m experiments.check_playable."""
from collections import Counter
from statistics import median
from time import perf_counter

from fastapi.testclient import TestClient
import networkx as nx

from app.main import app


def main():
    with TestClient(app) as client:
        for rooms in (10, 20, 30, 40, 50):
            times = []
            statuses = Counter()
            for seed in range(20):
                payload = dict(rooms=rooms, seed=seed, hallway_probability=0.25)
                start = perf_counter()
                response = client.post("/api/v1/dungeons", json=payload)
                ms = (perf_counter() - start) * 1000
                statuses[response.status_code] += 1
                if response.status_code == 409:
                    continue
                response.raise_for_status()
                d = response.json()
                g = nx.Graph(d["hallways"])
                assert len(g) == rooms and nx.is_connected(g) and nx.check_planarity(g)[0]
                assert nx.diameter(g) == d["insights"]["diameter"]
                assert set(nx.articulation_points(g)) == {c["room"] for c in d["insights"]["cuts"]}
                g.remove_nodes_from(d["key_pairs"].values())
                assert nx.is_connected(g) and nx.is_path(g, d["shortest_path"])
                times.append(ms)
            print(rooms, dict(statuses), "median API ms", round(median(times), 2) if times else None)


if __name__ == "__main__":
    main()
