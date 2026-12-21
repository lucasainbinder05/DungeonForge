"""Run locally from backend with python -m uvicorn app.main:app --reload."""
from typing import Literal

import networkx as nx
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

from app.algorithms.analytics import DungeonMetrics, analyze_dungeon
from app.algorithms.relaxation import RelaxationLevel
from app.generators.pipeline import generate_dungeon
from app.api_errors import ERROR_RESPONSES, register_error_handlers

app = FastAPI(title="DungeonForge", version="1.0.0")

register_error_handlers(app)


class DungeonRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    rooms: int = Field(default=30, ge=2, le=100)
    max_degree: int = Field(default=4, ge=2, le=4)
    hallway_probability: float = Field(default=0.25, ge=0, le=1)
    # Keep seeds exactly representable by JavaScript numbers.
    seed: int | None = Field(default=None, ge=0, le=2**53 - 1)
    level: Literal["strict", "extended", "relaxed"] = "relaxed"


class DungeonResponse(BaseModel):
    seed: int = Field(description="Successful seed. Reuse with the same settings to replay.")
    entrance: int
    exit_room: int
    rooms: list[int]
    hallways: list[tuple[int, int]]
    shortest_path: list[int]
    metrics: DungeonMetrics
    attempts: int


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/api/v1/dungeons",
    responses=ERROR_RESPONSES,
)
def create_dungeon(request: DungeonRequest) -> DungeonResponse:
    """Generate one validated dungeon."""

    result = generate_dungeon(
        request.rooms,
        seed=request.seed,
        max_degree=request.max_degree,
        hallway_probability=request.hallway_probability,
        level=RelaxationLevel[request.level.upper()],
    )
    adj = result.dungeon.adjacency
    # Store each undirected edge once. Stable ordering makes replay predictable.
    edges = sorted((u, v) for u in adj for v in adj[u] if u < v)
    graph = nx.Graph()
    graph.add_edges_from(edges)
    return DungeonResponse(
        seed=result.seed,
        entrance=result.entrance,
        exit_room=result.exit_room,
        rooms=sorted(adj),
        hallways=edges,
        shortest_path=nx.shortest_path(graph, result.entrance, result.exit_room),
        metrics=analyze_dungeon(result),
        attempts=result.attempt_count,
    )
