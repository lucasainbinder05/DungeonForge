"""From backend, run python -m experiments.compare_spanning_tree."""

from app.algorithms.traversal import is_connected
from app.generators.spanning_tree import generate_spanning_tree


def compare(n: int = 20, trials: int = 10_000) -> None:
    if n < 2 or trials < 1:
        raise ValueError("Use at least two rooms and one trial")
    print(f"{n} rooms, seeds 0..{trials - 1}, {n - 1} hallways per tree")
    print("cap   connected   avg leaves   avg junctions   avg degree-4 rooms")
    for cap in (2, 3, 4):
        leaves = junctions = four_way = connected = 0
        for seed in range(trials):
            tree = generate_spanning_tree(n, seed=seed, max_degree=cap)
            degrees = [tree.get_degree(i) for i in range(n)]
            if tree.hallway_count() != n - 1 or max(degrees) > cap:
                raise AssertionError(f"Invalid tree at cap={cap}, seed={seed}")
            connected += is_connected(tree)
            leaves += degrees.count(1)
            junctions += sum(d >= 3 for d in degrees)
            four_way += degrees.count(4)
        print(f"{cap:3}   {connected/trials:9.2%}   {leaves/trials:10.4f}"
              f"   {junctions/trials:13.4f}   {four_way/trials:18.4f}")


if __name__ == "__main__":
    compare()
