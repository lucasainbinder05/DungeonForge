import random

from app.algorithms.candidates import select_most_constrained
from app.algorithms.relationships import are_close_relatives
from app.algorithms.relaxation import RelaxationLevel, bounded_tree_distance
from app.models.dungeon import Dungeon
from app.models.search_stats import SearchStats


class SearchBudgetExceeded(RuntimeError):
    """The search stopped before it could establish feasibility."""


def required_level(
    room_a: int,
    room_b: int,
    parents: dict[int, int | None],
) -> RelaxationLevel:
    """Classify a pair already validated by get_candidates."""
    if are_close_relatives(room_a, room_b, parents):
        return RelaxationLevel.STRICT
    if bounded_tree_distance(room_a, room_b, parents, 4) is not None:
        return RelaxationLevel.EXTENDED
    return RelaxationLevel.RELAXED


def solve_dead_ends(
    dungeon: Dungeon,
    parents: dict[int, int | None],
    entrance: int,
    exit_room: int,
    rng: random.Random,
    max_degree: int = 4,
    level: RelaxationLevel = RelaxationLevel.STRICT,
    *,
    stats: SearchStats | None = None,
    max_nodes: int = 1000,
    max_depth: int = 200,
) -> bool:
    """Use a fresh SearchStats per call. Level caps the allowed relaxation."""
    if max_nodes < 1 or not 0 <= max_depth <= 200:
        raise ValueError("Use max_nodes >= 1 and max_depth between 0 and 200")
    if stats is None:
        stats = SearchStats()

    def search(depth: int) -> bool:
        if stats.nodes_visited >= max_nodes or depth > max_depth:
            stats.budget_exhausted = True
            raise SearchBudgetExceeded("Search limit reached")

        stats.nodes_visited += 1
        stats.max_depth_reached = max(stats.max_depth_reached, depth)
        choice = select_most_constrained(
            dungeon, parents, entrance, exit_room, rng, max_degree, level
        )
        if choice is None:
            return True

        room, candidates = choice
                # Determine the minimum relaxation level for each candidate.
        tiers = {
            candidate: required_level(room, candidate, parents)
            for candidate in candidates
        }

        # Prioritize stricter relationships.
        for target in sorted(candidates, key=lambda v: tiers[v]):
            dungeon.add_hallway(room, target)

            keep = False

            try:
                keep = search(depth + 1)

            finally:
                if not keep:
                    dungeon.remove_hallway(room, target)
                    stats.backtracks += 1

            if keep:
                if tiers[target] == RelaxationLevel.EXTENDED:
                    stats.extended_edges += 1

                elif tiers[target] == RelaxationLevel.RELAXED:
                    stats.relaxed_edges += 1

                return True

        return False

    return search(0)