"""Run locally from backend with python -m uvicorn app.main:app --reload."""
from time import perf_counter
from typing import Literal

import networkx as nx
from fastapi import FastAPI, Response
from pydantic import BaseModel, ConfigDict, Field

from app.algorithms.analytics import DungeonMetrics, analyze_dungeon
from app.algorithms.insights import Insights, analyze_map
from app.algorithms.relaxation import RelaxationLevel
from app.generators.playable import generate_dungeon
from app.algorithms.floorplan import floorplan
from app.algorithms.room_roles import Difficulty, Role, classify_rooms
from app.api_errors import ERROR_RESPONSES, register_error_handlers

app = FastAPI(title="DungeonForge", version="1.0.0")

register_error_handlers(app)


class DungeonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    rooms: int = Field(default=30, ge=2, le=50)
    max_degree: int = Field(default=4, ge=2, le=4)
    hallway_probability: float = Field(default=0.25, ge=0, le=1)
    # Keep seeds exactly representable by JavaScript numbers.
    seed: int | None = Field(default=None, ge=0, le=2**53 - 1)
    difficulty: Difficulty = "normal"
    level: Literal["strict", "extended", "relaxed"] = "relaxed"


class RunStats(BaseModel):
    nodes_visited: int
    backtracks: int
    budget_hits: int


class DungeonResponse(BaseModel):
    insights: Insights
    run: RunStats
    seed: int = Field(description="Successful seed. Reuse with the same settings to replay.")
    entrance: int
    exit_room: int
    rooms: list[int]
    hallways: list[tuple[int, int]]
    shortest_path: list[int]
    metrics: DungeonMetrics
    attempts: int
    difficulty: Difficulty
    room_roles: dict[int, Role]
    key_pairs: dict[int, int] = Field(description="Key mob ID to locked reward ID")
    positions: dict[int, tuple[int, int]]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/api/v1/dungeons",
    responses=ERROR_RESPONSES,
)
def create_dungeon(request: DungeonRequest, response: Response) -> DungeonResponse:
    """Generate one validated dungeon."""

    started = perf_counter()
    result = generate_dungeon(
        request.rooms,
        seed=request.seed,
        max_degree=request.max_degree,
        hallway_probability=request.hallway_probability,
        level=RelaxationLevel[request.level.upper()],
    )
    elapsed_ms = (perf_counter() - started) * 1000
    response.headers["Server-Timing"] = f"generation;dur={elapsed_ms:.3f}"
    adj = result.dungeon.adjacency
    # Store each undirected edge once. Stable ordering makes replay predictable.
    edges = sorted((u, v) for u in adj for v in adj[u] if u < v)
    graph = nx.Graph()
    graph.add_edges_from(edges)
    path = nx.shortest_path(graph, result.entrance, result.exit_room)
    roles, pairs = classify_rooms(graph, path, result.seed, request.difficulty)
    return DungeonResponse(
        insights=analyze_map(result.dungeon, result.entrance, result.exit_room),
        run=RunStats(
            nodes_visited=sum(a.nodes_visited for a in result.attempts),
            backtracks=sum(a.backtracks for a in result.attempts),
            budget_hits=sum(a.budget_exhausted for a in result.attempts),
        ),
        difficulty=request.difficulty,
        room_roles=roles,
        key_pairs=pairs,
        positions=floorplan(graph),
        seed=result.seed,
        entrance=result.entrance,
        exit_room=result.exit_room,
        rooms=sorted(adj),
        hallways=edges,
        shortest_path=path,
        metrics=analyze_dungeon(result),
        attempts=result.attempt_count,
    )
