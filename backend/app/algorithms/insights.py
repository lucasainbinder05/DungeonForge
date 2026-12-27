"""Structural analytics for undirected dungeons. All hallways count equally."""
from dataclasses import dataclass

from app.algorithms.analytics import degree_distribution, distance_metrics
from app.models.dungeon import Dungeon


@dataclass(frozen=True)
class Cut:
    room: int
    isolated: list[int]
    blocks_exit: bool


@dataclass(frozen=True)
class Insights:
    degrees: dict[int, int]
    average_distance: float
    diameter: int
    cuts: list[Cut]


def cut_impacts(dungeon: Dungeon, entrance: int, exit_room: int) -> list[Cut]:
    """Root DFS at the entrance. Report rooms lost from its side of each cut.

    The entrance has degree one in generated maps. For a general DFS root,
    report its cut status but leave isolated empty (no entrance remains).
    """
    order: list[int] = []
    discovery: dict[int, int] = {}
    low: dict[int, int] = {}
    cuts = []

    def visit(room: int, parent: int | None) -> None:
        discovery[room] = low[room] = len(order)
        order.append(room)
        children = 0
        lost = []
        for other in sorted(dungeon.adjacency[room]):
            if other == parent:
                continue
            if other in discovery:
                low[room] = min(low[room], discovery[other])
                continue
            children += 1
            visit(other, room)
            low[room] = min(low[room], low[other])
            # A back edge to room itself disappears when we remove room.
            # Only an edge to a strict ancestor provides a bypass.
            if parent is not None and low[other] >= discovery[room]:
                lost.extend(order[discovery[other]:])
        if lost or (parent is None and children > 1):
            cuts.append(Cut(room, sorted(lost), exit_room in lost))

    visit(entrance, None)
    if len(order) != dungeon.room_count():
        raise ValueError("Expected a connected dungeon")
    return sorted(cuts, key=lambda c: (-len(c.isolated), c.room))


def analyze_map(dungeon: Dungeon, entrance: int, exit_room: int) -> Insights:
    average, diameter = distance_metrics(dungeon)
    return Insights(degree_distribution(dungeon), average, diameter,
                    cut_impacts(dungeon, entrance, exit_room))
