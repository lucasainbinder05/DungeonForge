from copy import deepcopy

import pytest

from itertools import combinations
import networkx as nx
from app.algorithms.analytics import analyze_dungeon
from app.algorithms.validation import DungeonValidationError
from app.generators.pipeline import GenerationFailed, GenerationResult, generate_dungeon
from app.models.dungeon import Dungeon
from app.models.search_stats import SearchStats
from experiments import benchmark
from app.algorithms.analytics import degree_distribution
from app.algorithms.analytics import distance_metrics

def test_distances_are_measured_at_separate_stages():
    # Synthetic shortcuts deliberately bypass generation rules to test the math.
    d = Dungeon()
    parents = {0: None}
    for i in range(7):
        d.add_room(i)
        if i:
            parents[i] = i - 1
            d.add_hallway(i - 1, i)
    d.add_hallway(0, 3)
    d.add_hallway(0, 5)
    result = GenerationResult(d, 0, 6, parents, 17, [SearchStats()], [(0, 5)])
    before = deepcopy(d.adjacency)
    m = analyze_dungeon(result)
    assert (m.tree_steps, m.solved_steps, m.final_steps) == (6, 4, 2)
    assert (m.optional_steps_saved, m.cycles, m.optional_edges) == (2, 2, 1)
    assert d.adjacency == before


@pytest.mark.parametrize("p", [0.0, 0.25, 1.0])
def test_generated_distances(p):
    result = generate_dungeon(20, seed=17, hallway_probability=p)
    m = analyze_dungeon(result)
    assert 1 <= m.final_steps <= m.solved_steps <= m.tree_steps
    assert m.cycles == m.hallways - m.rooms + 1
    if p == 0:
        assert m.optional_edges == m.optional_steps_saved == 0


def test_failed_generation_is_counted(monkeypatch):
    def fail(*args, **kwargs):
        stats = SearchStats()
        stats.budget_exhausted = True
        raise GenerationFailed([stats])

    monkeypatch.setattr(benchmark, "generate_dungeon", fail)
    row = benchmark.run_trial(20, 0, 0.25)
    assert not row["success"]
    assert row["budget_hits"] == row["attempts"] == 1
    assert row["final_steps"] is None
    assert benchmark.summarize([row]).startswith("0/1")


def test_validation_errors_still_surface(monkeypatch):
    def invalid(*args, **kwargs):
        raise DungeonValidationError("invalid")

    monkeypatch.setattr(benchmark, "generate_dungeon", invalid)
    with pytest.raises(DungeonValidationError):
        benchmark.run_trial(20, 0, 0.25)


def test_summary_includes_failed_timings_only():
    good = dict(success=True, generation_ms=2, cycles=4, tree_steps=6,
                solved_steps=5, final_steps=3, optional_steps_saved=2)
    bad = dict(success=False, generation_ms=10)
    assert benchmark.summarize([good, bad]).split() == [
        "1/2", "6.00", "10.00", "4.00", "6.00", "5.00", "3.00", "2.00"
    ]


@pytest.mark.parametrize("seed", range(10))
def test_optional_hallway_distance(seed):

    base = generate_dungeon(
        20,
        seed=seed,
        hallway_probability=0.0
    )

    expanded = generate_dungeon(
        20,
        seed=seed,
        hallway_probability=1.0
    )

    base_metrics = analyze_dungeon(base)
    expanded_metrics = analyze_dungeon(expanded)

    assert base.seed == expanded.seed
    
    assert expanded_metrics.final_steps <= base_metrics.final_steps
    
    assert (
    expanded_metrics.cycles - base_metrics.cycles
    == expanded_metrics.optional_edges
)

def test_empty_degree_distribution():
    dungeon = Dungeon()

    assert degree_distribution(dungeon) == {}


def test_isolated_rooms():
    dungeon = Dungeon()

    for room in range(5):
        dungeon.add_room(room)

    assert degree_distribution(dungeon) == {0: 5}

def test_path_degree_distribution():
    dungeon = Dungeon()

    for room in range(5):
        dungeon.add_room(room)

    for room in range(dungeon.room_count() - 1):
        dungeon.add_hallway(room, room + 1)
    
    assert degree_distribution(dungeon) == {
        1: 2,
        2: 3
    }

def test_star_degree_distribution():
    dungeon = Dungeon()

    for room in range(5):
        dungeon.add_room(room)
    
    for room in range(4):
        dungeon.add_hallway(0, room + 1)

    assert degree_distribution(dungeon) == {
        1: 4,
        4: 1
    }

def test_empty_distance_metrics():
    dungeon = Dungeon()

    assert distance_metrics(dungeon) == (0.0, 0)


def test_single_room_distance_metrics():
    dungeon = Dungeon()
    dungeon.add_room(0)

    assert distance_metrics(dungeon) == (0.0, 0)


def test_disconnected_distance_metrics():
    dungeon = Dungeon()

    dungeon.add_room(0)
    dungeon.add_room(1)

    with pytest.raises(ValueError, match="connected"):
        distance_metrics(dungeon)

def test_path_distance_metrics():
    dungeon = Dungeon()

    for room in range(5):
        dungeon.add_room(room)
    
    for room in range(dungeon.room_count() - 1):
        dungeon.add_hallway(room, room + 1)

    average, diameter = distance_metrics(dungeon)

    assert average == pytest.approx(2.0)
    assert diameter == 4


def test_complete_distance_metrics():
    dungeon = Dungeon()

    for room in range(4):
        dungeon.add_room(room)

    for room_a, room_b in combinations(range(4), 2):
        dungeon.add_hallway(room_a, room_b)
        

    average, diameter = distance_metrics(dungeon)

    assert average == pytest.approx(1)
    assert diameter == 1

@pytest.mark.parametrize("seed", range(20))
def test_distance_metrics_against_networkx(seed):

    result = generate_dungeon(20, seed=seed)

    dungeon = result.dungeon

    graph = nx.Graph(dungeon.adjacency)

    average, diameter = distance_metrics(dungeon)

    assert average == nx.average_shortest_path_length(graph)
    assert diameter == nx.diameter(graph)