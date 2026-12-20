from dataclasses import dataclass


@dataclass
class SearchStats:
    nodes_visited: int = 0
    backtracks: int = 0
    max_depth_reached: int = 0
    budget_exhausted: bool = False
    extended_edges: int = 0
    relaxed_edges: int = 0