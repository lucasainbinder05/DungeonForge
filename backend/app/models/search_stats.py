from dataclasses import dataclass


@dataclass
class SearchStats:
    """Track statistics for a single backtracking search."""

    nodes_visited: int = 0
    backtracks: int = 0
    max_depth_reached: int = 0
    budget_exhausted: bool = False