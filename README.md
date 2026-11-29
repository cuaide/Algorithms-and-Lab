# Algorithms-and-Lab

Coursework and a self-contained project from an undergraduate Algorithms course, written in Python.
The main project is **Graph Explorer**, a desktop application that visualizes classic graph algorithms step by step:

- Breadth-first search (BFS)
- Depth-first search (DFS) with edge classification
- Topological sort (for directed acyclic graphs)
- Strongly connected components (SCC, Kosaraju's algorithm)

## Repository Layout

| Path | Contents |
| --- | --- |
| [`project/Algorithm-code/`](project/Algorithm-code/) | Graph Explorer (PySide6 GUI + Qt-independent graph model) |
| [`Assignment_02/`](Assignment_02/) | Linked list implementation |
| [`Assignment_03/`](Assignment_03/), [`BST_and_HashTable.ipynb`](BST_and_HashTable.ipynb) | Binary search tree (insert / delete / transplant) and hash table |
| [`Assignment_04/`](Assignment_04/) | Single-source shortest paths: Dijkstra and Bellman-Ford |

## Graph Explorer

### Features

- Build **directed or undirected** graphs interactively (add nodes, connect edges, drag, pan, zoom).
- Step-by-step playback (`Run`, `Step`, `Pause`, adjustable speed) showing the current node, the queue or stack, the visited set, and the traversal order.
- **BFS**: visits nodes reachable from a start node in breadth-first (level-by-level) order and shows the queue at each step.
- **DFS**: visits nodes reachable from a start node in depth-first order, shows the stack, and classifies edges:
  - Directed graphs: tree, back, forward, and cross edges.
  - Undirected graphs: tree and back edges only.
- **Topological sort**:
  - Defined only for directed acyclic graphs (DAGs); covers the whole graph, including disconnected nodes.
  - Detects cycles automatically: if DFS finds a back edge, the graph is reported as not a DAG and no ordering is produced.
  - Shows DFS edge classifications and builds the ordering in reverse order of finishing time.
- **SCC**: partitions a directed graph into groups of mutually reachable nodes using **Kosaraju's algorithm**.
- Neighbors are explored in ascending node-ID order, so the same graph always gives the same result.

### Algorithm Summary

All traversals are implemented in [`graph_model.py`](project/Algorithm-code/graph_model.py) on adjacency lists, independently of the GUI.
DFS, topological sort, and SCC use an **explicit stack instead of recursion**, so long paths do not hit Python's recursion limit.

| Algorithm | Core idea | Time |
| --- | --- | --- |
| BFS | FIFO queue; a node is marked discovered when it is enqueued, so it enters the queue at most once. | O(V + E) |
| DFS | LIFO stack; go as deep as possible before backtracking. White/gray/black coloring with discovery and finishing times is used to classify each edge. | O(V + E) |
| Topological sort | Run DFS over all nodes and list them in decreasing finishing time. A back edge (an edge to a gray ancestor) means a cycle, so no topological order exists. | O(V + E) |
| SCC (Kosaraju) | Pass 1: DFS on the graph to record finishing order. Pass 2: DFS on the reversed graph, starting roots in decreasing finishing time; each tree of the second pass is one SCC. | O(V + E) |

The bounds above are for the algorithms themselves. For visualization, this implementation also sorts each adjacency list (for reproducible order) and stores a snapshot of the queue/stack, visited set, and order at every step, which adds memory and time on large graphs. The application is meant for teaching and practice, not for large inputs.

### How to Run

Requires Python 3.10+ and PySide6. It was validated on Windows with Python 3.13 and PySide6 6.12; macOS and Linux have not been tested directly.

```powershell
cd project
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r Algorithm-code\requirements.txt
.\.venv\Scripts\python.exe Algorithm-code\main.py
```

On macOS/Linux, use `.venv/bin/python` instead of `.\.venv\Scripts\python.exe`.

The graph model can also be used without the GUI. From `project/Algorithm-code/`:

```python
from graph_model import GraphModel

model = GraphModel()
model.set_directed(True)            # set direction before adding edges
a, b, c = [model.add_node() for _ in range(3)]
model.add_edge(a, b)
model.add_edge(b, c)

print(model.bfs_steps(a)[-1]["order"])     # [1, 2, 3]
steps, is_dag = model.topo_steps()
print(is_dag, steps[-1]["order"])          # True [1, 2, 3]
_, components, groups = model.scc_kosaraju(collect_steps=False)
```

See the [Graph Explorer user guide](project/Algorithm-code/README.md) for the full controls and model API, and the [refactoring notes](project/Algorithm-code/REFACTORING.md) for the bugs that were fixed (e.g., duplicate BFS enqueues, undirected parent edges misclassified as back edges, recursion limits) and why.

### Limitations

- Deleting individual nodes or edges, saving/loading graphs, self-loops, and parallel edges are not supported.
- Algorithms run synchronously on the UI thread, and per-step snapshots grow with graph size.
- Edge colors show the final classification rather than being revealed progressively during playback.
