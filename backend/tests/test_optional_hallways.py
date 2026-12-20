import pytest

from app.algorithms.dead_ends import find_dead_ends
from app.algorithms.planarity import is_planar
from app.algorithms.relationships import are_close_relatives
from app.generators.pipeline import generate_dungeon


@pytest.mark.parametrize("p", [-0.1, 1.1, float("nan"), True])
def test_invalid_probability(p):
    with pytest.raises(ValueError):
        generate_dungeon(20, seed=17, hallway_probability=p)


def test_optional_hallways():
    base = generate_dungeon(20, seed=17)
    result = generate_dungeon(20, seed=17, hallway_probability=1)
    d = result.dungeon

    assert base.optional_hallways == []
    assert result.optional_hallways
    assert result.parents == base.parents
    assert (result.entrance, result.exit_room) == (base.entrance, base.exit_room)
    assert d.hallway_count() == base.dungeon.hallway_count() + len(result.optional_hallways)
    assert is_planar(d)
    assert d.get_degree(result.exit_room) == 1
    assert max(map(len, d.adjacency.values())) <= 4
    assert not find_dead_ends(d, result.entrance, result.exit_room)
    for a, b in result.optional_hallways:
        assert are_close_relatives(a, b, result.parents)
        assert b not in base.dungeon.get_neighbors(a)
        assert b in d.get_neighbors(a)

def test_cycle_count():
    base = generate_dungeon(
        20,
        seed=17,
        hallway_probability=0.0
    )

    expanded = generate_dungeon(
        20,
        seed=17,
        hallway_probability=1.0
    )

    assert base.cycle_count == 4

    k = len(expanded.optional_hallways)

    assert expanded.cycle_count == base.cycle_count + k