import pytest
from app.algorithms.dead_ends import find_dead_ends
from app.algorithms.planarity import is_planar
from app.algorithms.traversal import is_connected
from app.algorithms.relaxation import RelaxationLevel
from app.generators.pipeline import generate_dungeon, GenerationFailed


def test_unnecessary_relaxation():
    result = generate_dungeon(20, seed=17, max_attempts=1)
    stats = result.attempts[0]
    assert stats.extended_edges == stats.relaxed_edges == 0
    assert not stats.budget_exhausted
    assert not find_dead_ends(result.dungeon, result.entrance, result.exit_room)


def test_retry_and_replay():
    result = generate_dungeon(20, seed=18, level=RelaxationLevel.STRICT)
    assert len(result.attempts) > 1
    assert not result.attempts[0].budget_exhausted
    replay = generate_dungeon(20, seed=result.seed, level=RelaxationLevel.STRICT, max_attempts=1)
    assert replay.dungeon.adjacency == result.dungeon.adjacency
    assert (replay.entrance, replay.exit_room) == (result.entrance, result.exit_room)


def test_budget_failure():
    with pytest.raises(GenerationFailed) as err:
        generate_dungeon(20, seed=17, max_nodes=1, max_attempts=2)
    assert len(err.value.attempts) == 2
    assert all(s.budget_exhausted for s in err.value.attempts)


@pytest.mark.parametrize("seed", [0, 17, 18, 19])
def test_constraints(seed):
    r = generate_dungeon(20, seed=seed)
    assert is_connected(r.dungeon) and is_planar(r.dungeon)
    assert r.dungeon.get_degree(r.exit_room) == 1
    assert not find_dead_ends(r.dungeon, r.entrance, r.exit_room)
    assert max(map(len,r.dungeon.adjacency.values())) <= 4

def test_generation_statistics():
    result = generate_dungeon(20, seed=17)

    assert result.attempt_count == len(result.attempts)

    assert result.total_backtracks == sum(
        attempt.backtracks for attempt in result.attempts
    )

    assert result.total_nodes_visited == sum(
        attempt.nodes_visited for attempt in result.attempts
    )

    assert result.total_nodes_visited > 0