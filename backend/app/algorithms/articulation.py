from app.models.dungeon import Dungeon


def find_articulation_points(dungeon: Dungeon) -> set[int]:
    """
    Find all articulation points using Tarjan's algorithm.

    Time complexity: O(V + E)
    Auxiliary space: O(V + E) with copied neighbor sets
    """

    discovery: dict[int, int] = {}
    low: dict[int, int] = {}
    articulation_points: set[int] = set()

    time = 0

    def dfs(current: int, parent: int | None) -> None:
        nonlocal time

        discovery[current] = time
        low[current] = time
        time += 1

        children = 0

        for neighbor in dungeon.get_neighbors(current):

            if neighbor == parent:
                continue

            if neighbor not in discovery:

                children += 1

                dfs(neighbor, current)

                low[current] = min(low[current], low[neighbor])

                if parent is not None and low[neighbor] >= discovery[current]:
    articulation_points.add(current)

            else:

                low[current] = min(low[current], discovery[neighbor])

        if parent is None and children > 1:
    articulation_points.add(current)

    for room in dungeon.adjacency:

        if room not in discovery:
            dfs(room, None)

    return articulation_points