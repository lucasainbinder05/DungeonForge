"""Run from backend with python -m visualization.solver_preview."""
import random
from copy import deepcopy

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.patches import FancyArrowPatch

from app.algorithms.backtracking import solve_dead_ends
from app.algorithms.dead_ends import find_dead_ends
from app.algorithms.endpoints import select_endpoints
from app.algorithms.planarity import to_networkx
from app.algorithms.relationships import build_parent_map
from app.generators.spanning_tree import generate_spanning_tree
from app.models.dungeon import Dungeon
from visualization.preview import tree_layout
plt.rcParams["keymap.pan"] = []

BG, INK, MUTED = "#101926", "#eef5ff", "#a7bbd1"
START, END, DEAD = "#55e4ae", "#ff8086", "#fb923c"
ROUTE, NEW = "#ffca63", "#62deed"
INTERVAL_MS = 650
MAX_ATTEMPTS = 60


class SearchLimit(Exception):
    """Stop a long preview without touching the displayed dungeon."""


class RecordingDungeon(Dungeon):
    """Record real solver edits on an isolated copy of the original tree."""

    def __init__(self, original):
        super().__init__()
        self.adjacency = deepcopy(original.adjacency)
        self.events = []
        self.attempts = 0

    def add_hallway(self, room_a, room_b):
        if self.attempts >= MAX_ATTEMPTS:
            raise SearchLimit
        super().add_hallway(room_a, room_b)
        self.attempts += 1
        self.events.append(("Add", room_a, room_b))

    def remove_hallway(self, room_a, room_b):
        super().remove_hallway(room_a, room_b)
        self.events.append(("Undo", room_a, room_b))


class Preview:
    def __init__(self, seed=17):
        self.fig, self.ax = plt.subplots(figsize=(12, 7.5), facecolor=BG)
        self.fig.subplots_adjust(left=.055, right=.955, top=.81, bottom=.16)
        self.timer = self.fig.canvas.new_timer(interval=INTERVAL_MS)
        self.timer.add_callback(self.step)
        self.fig.canvas.mpl_connect("key_press_event", self.on_key)
        self.fig.canvas.mpl_connect("close_event", lambda event: self.timer.stop())
        self.load(seed)

    def load(self, seed):
        self.timer.stop()
        self.seed = seed
        self.original = generate_spanning_tree(20, seed=seed)
        self.start, self.end = select_endpoints(self.original, seed=seed)
        self.parents = build_parent_map(self.original, self.start)
        self.base = to_networkx(self.original)
        self.pos = tree_layout(self.base, self.start)
        self.reset()

    def reset(self):
        self.timer.stop()
        self.playing = False
        self.dungeon = deepcopy(self.original)
        self.events = []
        self.index = 0
        self.draw("Original tree")

    def play(self):
        self.reset()
        trial = RecordingDungeon(self.original)
        try:
            solved = solve_dead_ends(
                trial, self.parents, self.start, self.end, random.Random(self.seed)
            )
        except SearchLimit:
            self.draw("Preview limit reached · original tree restored")
            return
        self.events = trial.events
        self.result = "Solved" if solved else "No strict solution"
        if not self.events:
            self.draw(self.result)
            return
        self.playing = True
        self.draw("Starting strict search")
        self.timer.start()

    def step(self):
        if not self.playing:
            return
        action, a, b = self.events[self.index]
        if action == "Add":
            self.dungeon.add_hallway(a, b)
        else:
            self.dungeon.remove_hallway(a, b)
        self.index += 1
        status = f"{action} {a}–{b}   ·   {self.index}/{len(self.events)}"
        if self.index == len(self.events):
            self.playing = False
            self.timer.stop()
            status = f"{self.result}   ·   {status}"
        self.draw(status)

    def on_key(self, event):
        key = (event.key or "").lower()
        if key == "b" and not self.playing:
            self.play()
        elif key == "r":
            self.reset()
        elif key == "n":
            self.load(self.seed + 1)
        elif key == "p" and self.seed > 0:
            self.load(self.seed -1)

    def draw(self, status):
        ax = self.ax
        ax.clear()
        ax.set_axis_off()
        graph = to_networkx(self.dungeon)
        dead = find_dead_ends(self.dungeon, self.start, self.end)
        path = nx.shortest_path(graph, self.start, self.end)
        route = {frozenset(edge) for edge in zip(path, path[1:])}
        ax.set_title("DungeonForge   /   Dead-end solver", loc="left", pad=44,
                     color=INK, weight="bold", fontsize=18)
        ax.text(0, 1.04, f"Seed {self.seed}    •    {len(graph)} rooms    •    "
                f"{graph.size()} hallways    •    {len(dead)} dead ends    •    "
                f"{len(path)-1} steps to exit", transform=ax.transAxes, color=MUTED)
        ax.text(1, 1.11, status, ha="right", color=NEW, weight="bold",
                transform=ax.transAxes)

        # Keep the tree fixed. A cyan outline distinguishes new route edges.
        for a, b in graph.edges:
            added = not self.base.has_edge(a, b)
            on_route = frozenset((a, b)) in route
            curve = "arc3,rad=0.26" if added else "arc3,rad=0"
            def line(color, width):
                ax.add_patch(FancyArrowPatch(
                    self.pos[a], self.pos[b], arrowstyle="-", connectionstyle=curve,
                    color=color, linewidth=width, zorder=1))
            line(NEW if added else "#58748e", 6 if added and on_route else 2)
            if on_route:
                line(ROUTE, 3)

        colors = {v: "#c6d9ed" for v in graph}
        for room in dead:
            colors[room] = DEAD
        colors[self.start], colors[self.end] = START, END
        nx.draw_networkx_nodes(graph, self.pos, ax=ax, node_size=780,
                               node_color=[colors[v] for v in graph])
        nx.draw_networkx_labels(graph, self.pos, ax=ax, font_color=BG, font_weight="bold")
        x, y = zip(*self.pos.values())
        ax.set_xlim(-.65, max(x)+.65)
        ax.set_ylim(min(y)-.65, .65)
        for left, label, color in [
            (0, f"●  Entrance {self.start}", START), (.21, f"●  Exit {self.end}", END),
            (.37, "●  Dead end", DEAD), (.56, "━  Shortest path", ROUTE),
            (.81, "━  New hallway", NEW)
        ]:
            ax.text(left, -.045, label, transform=ax.transAxes, color=color, fontsize=11)
        ax.text(
    0, -.15,
    "B   Solve / replay       R   Reset       P   Previous seed       N   Next seed",
    transform=ax.transAxes,
    color=INK,
    weight="bold"
)
        self.fig.canvas.draw_idle()

if __name__ == "__main__":
    preview = Preview()
    plt.show()
