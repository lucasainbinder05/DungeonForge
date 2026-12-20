from dataclasses import dataclass, field
from random import Random

from app.algorithms.backtracking import SearchBudgetExceeded, solve_dead_ends
from app.algorithms.endpoints import select_endpoints
from app.algorithms.relationships import build_parent_map
from app.algorithms.relaxation import RelaxationLevel
from app.generators.spanning_tree import generate_spanning_tree
from app.models.dungeon import Dungeon
from app.models.search_stats import SearchStats
from app.algorithms.optional_hallways import add_optional_hallways
from app.algorithms.validation import validate_dungeon

@dataclass
class GenerationResult:
    dungeon: Dungeon
    entrance: int
    exit_room: int
    parents: dict[int, int | None]
    seed: int
    attempts: list[SearchStats]
    optional_hallways: list[tuple[int, int]] = field(default_factory=list)

    @property
    def attempt_count(self) -> int:
        """Return the total number of generation attempts."""
        return len(self.attempts)

    @property
    def total_backtracks(self) -> int:
        """Return the total backtracks across all attempts."""
        return sum(
            attempt.backtracks for attempt in self.attempts
        )

    @property
    def total_nodes_visited(self) -> int:
        """Return the total search nodes across all attempts."""
        return sum(
            attempt.nodes_visited for attempt in self.attempts
        )
    @property
    def cycle_count(self) -> int:
        """Return the number of independent cycles in the dungeon."""
        return (self.dungeon.hallway_count() - self.dungeon.room_count() + 1)


class GenerationFailed(RuntimeError):
    def __init__(self, attempts):
        self.attempts = attempts
        super().__init__(f"No dungeon generated in {len(attempts)} attempts")


def generate_dungeon(
    n: int,
    seed: int | None = None,
    *,
    max_degree: int = 4,
    hallway_probability: float = 0.0,
    level: RelaxationLevel = RelaxationLevel.RELAXED,
    max_attempts: int = 25,
    max_nodes: int = 1000,
    max_depth: int = 200,
) -> GenerationResult:
    if n < 2 or max_attempts < 1 or not 2 <= max_degree <= 4:
        raise ValueError("Need 2+ rooms, 1+ attempts and degree cap 2–4")
    if seed is not None and (type(seed) is not int or seed < 0):
        raise ValueError("Seed must be a nonnegative integer")
    if(
        type(hallway_probability) not in (int, float)
        or not 0 <= hallway_probability <= 1
    ):
        raise ValueError(
            "hallway_probability must be a number between 0 and 1"
        )

    retries = Random(seed)
    attempts = []
    for i in range(max_attempts):
        current = seed if i == 0 and seed is not None else retries.getrandbits(53)
        tree = generate_spanning_tree(n, seed=current, max_degree=max_degree)
        start, end = select_endpoints(tree, seed=current)
        parents = build_parent_map(tree, start)
        stats = SearchStats()
        attempts.append(stats)

        try:
            solved = solve_dead_ends(
                tree, parents, start, end, Random(current),
                max_degree=max_degree, level=level, stats=stats,
                max_nodes=max_nodes, max_depth=max_depth,
            )
        except SearchBudgetExceeded:
            continue

        if not solved:
            continue

        added = add_optional_hallways(
            tree,
            parents,
            end,
            max_degree,
            hallway_probability,
            Random(f"optional:{current}")
        )

        validate_dungeon(
            tree,
            start,
            end,
            parents,
            expected_rooms=n,
            max_degree=max_degree
        )

        return GenerationResult(
            tree,
            start,
            end,
            parents,
            current,
            attempts,
            added
        )

    raise GenerationFailed(attempts)

