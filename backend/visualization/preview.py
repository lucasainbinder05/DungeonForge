import matplotlib.pyplot as plt
import networkx as nx

from app.algorithms.endpoints import select_endpoints
from app.algorithms.planarity import to_networkx
from app.generators.spanning_tree import generate_spanning_tree
from app.algorithms.dead_ends import find_dead_ends

BG = "#101926"
INK = "#eef5ff"

DEAD_END = "#fb923c"
START = "#55e4ae"
END = "#ff8086"
ROUTE = "#ffca63"

def tree_layout(graph, start):
    """Position rooms according to their depth and ancestry."""

    tree = nx.bfs_tree(
        graph,
        start,
        sort_neighbors=sorted
    )

    depths = nx.single_source_shortest_path_length(tree, start)

    y = {}
    row = 0

    for node in nx.dfs_postorder_nodes(tree, start):
        children = list(tree.successors(node))

        if children:
            y[node] = (
                y[children[0]] + y[children[-1]]
            ) / 2
        else:
            y[node] = row
            row -= 1

    return {
        v: (depths[v], y[v])
        for v in tree
    }

def draw(ax, seed):
    dungeon = generate_spanning_tree(20, seed=seed)

    start, end = select_endpoints(dungeon, seed=seed)

    graph = to_networkx(dungeon)

    pos = tree_layout(graph, start)

    path = nx.shortest_path(graph, start, end)
    dead_ends = find_dead_ends(dungeon, start, end)

    ax.clear()
    ax.set_axis_off()

    ax.set_title(
        "DungeonForge   /   Spanning tree",
        loc="left",
        color=INK,
        fontsize=18,
        weight="bold",
        pad=26
    )

    ax.text(
        0,
        1.01,
        f"Seed {seed}     •     {len(graph)} rooms     •     "
        f"{graph.size()} hallways     •     "
        f"{len(dead_ends)} dead ends     •     "
        f"{len(path)-1} steps to exit",
        transform=ax.transAxes,
        color="#a7bbd1",
        fontsize=11
    )

    # Draw ordinary hallways.
    nx.draw_networkx_edges(
        graph,
        pos,
        ax=ax,
        edge_color="#58748e",
        width=2
    )

    # Highlight the shortest path.
    nx.draw_networkx_edges(
        graph,
        pos,
        ax=ax,
        edgelist=list(nx.utils.pairwise(path)),
        edge_color=ROUTE,
        width=3
    )

    colors = {v: "#c6d9ed" for v in graph}

    for dead_end in dead_ends:
        colors[dead_end] = DEAD_END

    colors[start] = START
    colors[end] = END

    # Draw rooms.
    nx.draw_networkx_nodes(
        graph,
        pos,
        ax=ax,
        node_size=820,
        node_color=[colors[v] for v in graph]
    )

    # Draw room identifiers.
    nx.draw_networkx_labels(
        graph,
        pos,
        ax=ax,
        font_color=BG,
        font_weight="bold"
    )

    ax.margins(0.06, 0.08)

    # Draw legend.
    for x, text, color in [
        (0, f"●  Entrance {start}", START),
        (0.21, f"●  Exit {end}", END),
        (0.37, "●  Dead end", DEAD_END),
        (0.56, "━  Shortest path", ROUTE),
        (0.83, "N   Next seed", INK)
]:
        ax.text(
            x,
            -0.035,
            text,
            color=color,
            transform=ax.transAxes,
            fontsize=11
        )

if __name__ == "__main__":

    seed = 17

    fig, ax = plt.subplots(
        figsize=(11, 7),
        facecolor=BG
    )

    fig.subplots_adjust(
        left=0.06,
        right=0.96,
        top=0.84,
        bottom=0.1
    )

    def on_key(event):
        global seed

        if event.key == "n":
            seed += 1
            draw(ax, seed)
            fig.canvas.draw_idle()

    fig.canvas.mpl_connect(
        "key_press_event",
        on_key
    )

    draw(ax, seed)

    plt.show()

