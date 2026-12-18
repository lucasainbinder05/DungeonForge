"""From backend, run python -m experiments.compare_erdos_renyi."""

from math import comb, sqrt
from statistics import mean

from app.algorithms.traversal import is_connected
from app.generators.erdos_renyi import generate_erdos_renyi


def compare(n: int, p: float, trials: int) -> None:
    counts = []
    connected = 0
    for seed in range(trials):
        dungeon = generate_erdos_renyi(n, p, seed)
        counts.append(dungeon.hallway_count())
        connected += is_connected(dungeon)

    expected = comb(n, 2) * p
    stderr = sqrt(expected * (1 - p) / trials)
    print(f"n={n}, p={p}, seeds=0..{trials - 1}")
    print(f"Mean hallways: expected {expected:.4f}, observed {mean(counts):.4f}")
    print(f"Theoretical standard error of mean: {stderr:.4f}")
    print(f"Connected: {connected}/{trials} ({connected / trials:.2%})")


if __name__ == "__main__":
    compare(n=20, p=0.3, trials=10_000)
