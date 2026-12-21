"""Integer, straight-line planar layouts for the playable map."""
import networkx as nx

from app.algorithms.validation import DungeonValidationError


def floorplan(graph: nx.Graph) -> dict[int, tuple[int, int]]:
    """Preserve every original edge, with no bends or drawing-only rooms."""
    planar, embedding = nx.check_planarity(graph)
    if not planar:
        raise DungeonValidationError("A crossing-free drawing requires a planar graph")

    # No NumPy dependency. Extra triangulation edges exist only inside NetworkX.
    points = nx.combinatorial_embedding_to_pos(embedding, fully_triangulate=False)
    return {room: tuple(points[room]) for room in sorted(graph)}
