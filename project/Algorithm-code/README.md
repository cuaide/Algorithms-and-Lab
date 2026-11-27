# Graph Explorer User Guide

A PySide6 desktop application for building graphs and exploring breadth-first search (BFS), depth-first search (DFS), topological sorting, and strongly connected components (SCCs) step by step.

## 1. Installation and Startup

Run the PowerShell commands below from the project root, which contains the `Algorithm-code` folder. Python 3.10 or later is required. The application was validated on **Windows with Python 3.13.14 and PySide6 6.12.0**.

### Run from This Workspace

A local `.venv` environment was created during validation.

```powershell
.\.venv\Scripts\python.exe Algorithm-code\main.py
```

### Set Up on Another Computer

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r Algorithm-code\requirements.txt
.\.venv\Scripts\python.exe Algorithm-code\main.py
```

If the `python` command is unavailable, use the full path to your Python executable. If the Python launcher is installed, you can also create the environment with `py -3 -m venv .venv`. The commands above work without activating the virtual environment.

On macOS or Linux, replace the virtual environment's executable path with `.venv/bin/python`. These platforms have not been directly tested.

## 2. Editing Graphs

The application opens with a sample graph containing five nodes, A through E, and five directed edges. `Directed` is enabled by default, so connecting nodes in Edge Mode creates edges with arrowheads.

| Action | Behavior |
| --- | --- |
| `Add Node` / `N` | Add a node. Labels follow the sequence A–Z, A1–Z1, and so on. |
| Double-click an empty area with the left mouse button | Add a node at the clicked position. |
| Drag a node | Move the node and update its connected edges. |
| Drag an empty area | Pan the canvas. |
| `Ctrl` + mouse wheel | Zoom in or out. Zoom levels are limited to -10 through 20. |
| `Edge Mode` / `E` | Toggle edge creation mode. |
| Click two nodes in Edge Mode | Create an arrow from the first node to the second, then turn Edge Mode off. With `Directed` disabled, create an undirected edge without an arrowhead. |
| Click a node outside Edge Mode | Select the starting node for BFS or DFS. |
| `Clear` | Remove all nodes, edges, and results, then restore the default directed mode. |

To create a directed graph, select **`Clear` → add nodes and edges**. To create an undirected graph, select **`Clear` → uncheck `Directed` → add nodes and edges**. You cannot change the direction setting while edges exist, because doing so would change the meaning of existing connections.

Duplicate edges and self-loops are not supported. In an undirected graph, A–B and B–A represent the same edge. In a directed graph, A→B and B→A can both exist; they are drawn along the same line and may overlap.

## 3. Running Algorithms

1. Select an algorithm from `Algorithm`.
2. For BFS or DFS, choose a `Start node`. You can also click a node to select it.
3. Select `Run` for automatic playback or `Step` to advance one step at a time.
4. Select `Pause` to stop playback and `Run` to resume.
5. Select `Reset Run` to clear the results while keeping the graph.

| Control | Behavior |
| --- | --- |
| `Run` / `R` | Start a new traversal or resume a paused one. A completed traversal restarts from the beginning. |
| `Step` / `S` | Pause automatic playback and advance one step. At the final step, keep the completed state. |
| `Pause` | Pause automatic playback at the current step. |
| `Space` | Toggle playback and pause. |
| `Speed` | Set the delay between steps, from 200 to 1500 ms. Lower values mean faster playback. |

Adding a node or edge, changing the starting node, or selecting another algorithm clears the previous traversal and its displayed results. Moving a node preserves the results because the graph's connections remain unchanged. Adding a node also preserves the selected starting node.

### Algorithm Behavior

| Algorithm | Scope and Result | Requirements |
| --- | --- | --- |
| BFS | Visit nodes reachable from the starting node in breadth-first order and display the queue. | Directed or undirected graph. |
| DFS | Visit nodes reachable from the starting node in depth-first order and display the stack and edge classifications. | Directed or undirected graph. |
| Topological Sort | Produce a topological ordering of the entire graph, including disconnected nodes. | Directed acyclic graph (DAG). |
| SCC | Partition the entire graph into groups of mutually reachable nodes. | Directed graph. |

BFS and DFS do not visit nodes that are unreachable from the starting node. Neighbors are explored in ascending internal node ID order so the same graph produces reproducible results.

If topological sorting detects a cycle, the application displays a warning and does not start playback. The Back edge display helps identify the detected cycle. SCC computation works on directed graphs that contain cycles.

## 4. Reading Results

- `Queue` / `Stack`: The current queue or DFS stack. For SCC playback, `Current SCC` shows the nodes in the current component.
- `Visited`: Nodes whose visits have been processed, displayed in internal ID order. Use `Traversal Order` to see the order in which they were visited.
- `Traversal Order`: The discovery order for BFS/DFS, the accumulated ordering for topological sorting, or the component visitation order for SCC.
- `SCC Groups`: All components are displayed once computation finishes; playback then advances one component at a time. Group numbers are identifiers assigned during traversal, not rankings.
- The current node has an amber border, visited nodes have blue borders, and nodes currently in the queue or stack have dashed borders.

DFS and topological sorting use these edge colors: Tree = green, Back = orange, Forward = blue, and Cross = light gray. Undirected DFS uses only Tree and Back classifications. Edge colors show the **final computed classification**, rather than revealing classifications progressively during playback.

## 5. Code Structure

| File | Responsibility |
| --- | --- |
| `main.py` | Create the QApplication, apply the theme, display the main window, and return the exit code. |
| `controller.py` | Build the UI, manage graph editing and traversal state, control the timer, and display results. |
| `graph_model.py` | Store graph data and implement BFS, DFS, topological sorting, and Kosaraju's SCC algorithm independently of Qt. |
| `graphics_items.py` | Draw nodes and edges, handle mouse input, and update edge positions when nodes move. |
| `graph_view.py` | Handle panning, zooming, and node creation by double-clicking empty space. |
| `ui_theme.py` | Apply application and selection colors. |
| `requirements.txt` | Declare runtime dependencies. |
| `tests/test_graph_model.py` | Test algorithm correctness and model boundary conditions. |
| `tests/test_gui.py` | Run integration tests with real Qt objects and mouse events. |

### Model API

Start Python from the `Algorithm-code` folder to use the model without the GUI:

```python
from graph_model import GraphModel

model = GraphModel()
model.set_directed(True)  # Set the direction before adding edges.
a, b, c = [model.add_node() for _ in range(3)]
model.add_edge(a, b)
model.add_edge(b, c)

print(model.bfs_steps(a)[-1]["order"])  # [1, 2, 3]
steps, is_dag = model.topo_steps()
print(is_dag, steps[-1]["order"])      # True [1, 2, 3]
_, components, groups = model.scc_kosaraju(collect_steps=False)
```

Each traversal step is a dictionary containing `current`, `struct`, `visited`, and `order`. Lists are copied for each step, so subsequent computation does not modify earlier snapshots. Returned lists are mutable; callers should treat them as read-only.

- `add_edge(u, v)`: Return `True` when an edge is created or `False` for a duplicate. Raise `ValueError` for missing endpoints or self-loops.
- `set_directed(flag)`: Raise `ValueError` if changing the direction while edges exist. Setting the current value again is allowed.
- `bfs_steps(start)` / `dfs_steps(start)`: Return an empty list if the starting node does not exist.
- `topo_steps()`: Return `(steps, is_dag)`. For an undirected graph, return `([], False)`. For a cyclic directed graph, return `False` as the second value and leave each step's `order` empty. An empty directed graph is a valid DAG.
- `scc_kosaraju()`: Return `(steps, components, group_map)`. For an undirected graph, return `([], [], {})`.
- `scc_kosaraju(collect_steps=False)`: Compute SCC results without creating traversal snapshots. The UI uses this option to avoid generating unused steps.
- `reset_traversal()`: Clear traversal metadata while preserving the graph.
- `clear()`: Remove the entire graph, reset the direction to undirected, and reset node ID allocation. The UI then restores its default directed mode.

Changing `nodes`, `edges`, or `directed` directly bypasses validation and result invalidation. Use the methods above to modify the graph. `has_cycle` describes the scope explored by the most recent DFS-based computation; BFS does not detect cycles.

## 6. Validation

Run these commands from the project root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s Algorithm-code\tests -v
.\.venv\Scripts\python.exe -m compileall -q Algorithm-code
```

To run only the algorithm tests, which do not require PySide6:

```powershell
python -m unittest discover -s Algorithm-code\tests -p test_graph_model.py -v
```

GUI tests use the `offscreen` platform and do not open desktop windows. They are skipped if PySide6 is unavailable. In the previous validation run, **all 38 tests passed**, including the GUI tests, with no tests skipped.

Coverage includes BFS queue behavior on a diamond graph, undirected trees and cycles, all four directed DFS edge types, topological ordering constraints for every edge, graphs longer than Python's recursion limit, SCC comparison against an independent reachability calculation, node movement, real mouse clicks, and playback state transitions.

## 7. Scope and Limitations

This application is intended for teaching and practice. Algorithms and traversal snapshots are computed synchronously on the UI thread. Storing visited nodes and traversal order at every step increases memory use and processing time for large graphs. Removing recursion errors does not guarantee immediate responses on large inputs.

The underlying BFS/DFS/SCC traversals take O(V+E) time with adjacency lists. Actual execution also includes neighbor sorting, snapshot copying, and sorting of visited nodes. With S snapshots, worst-case snapshot storage is O(SV). Deleting individual nodes or edges, saving or loading graph files, self-loops, and duplicate parallel edges are not implemented.

See the [Refactoring Notes](REFACTORING.md) for the original issues and the reasons behind each change.
