# Refactoring Notes and Rationale

This refactoring covers all six original Python files in `Algorithm-code`. It preserves the application's interface and four graph algorithms while fixing incorrect results, inconsistent playback state, and duplicated logic.

## 1. Algorithm and Model Changes

| Original Issue or Trigger | Change | Rationale |
| --- | --- | --- |
| BFS could enqueue D twice when paths converge, such as A→B, A→C, B→D, and C→D. | Mark nodes as `discovered` when they are enqueued. | The final visit order could be correct while the queue visualization contained duplicates and unnecessary steps. |
| Undirected DFS classified the reverse of a parent–child edge as a Back edge. | Skip the adjacency entry pointing back to the parent. | Prevent an undirected tree from being incorrectly reported as cyclic. |
| The two adjacency entries for an undirected edge could be classified separately as Tree and Forward edges. | For undirected graphs, classify only Tree edges and Back edges to ancestors. | Prevent a single edge from receiving multiple classifications and colors. |
| The model's topological sort could accept an undirected graph as a DAG. | Check the directed-graph requirement in the model. | Enforce the algorithm's preconditions even when the model is used without the UI. |
| Topological steps contained reverse finishing order even when the graph had a cycle. | Clear `order` in unsuccessful topological results. | Avoid presenting reverse finishing order as a valid topological ordering on a cyclic graph. |
| Topological sorting and SCC used recursive DFS. | Replace recursion with explicit stacks and loops. | Avoid `RecursionError` on long paths and large strongly connected components. |
| DFS and topological sorting duplicated timestamp, color, and edge-classification logic. | Share the implementation through `_depth_first()`. | Reduce the risk of fixing one algorithm while leaving inconsistent behavior in another. |
| SCC generated an entire topological animation just to obtain finishing order; the UI also discarded the SCC traversal animation. | Skip first-pass snapshots and support `collect_steps=False` for the second pass. | Avoid generating large collections of steps that will never be displayed. |
| Cycle flags, edge classifications, or SCC metadata could survive a later computation or graph edit. | Call `reset_traversal()` for new computations and graph changes. | Prevent previous results from appearing to describe the current graph or traversal. |
| `add_edge()` silently ignored missing endpoints and stored duplicate edges. | Move endpoint validation and duplicate handling into the model. | Keep the graphical edges and model data consistent. |
| Converting a visited set directly into a list did not specify its display order. | Sort visited nodes by ID and centralize snapshot creation in `make_step()`. | Provide reproducible displays and maintain snapshot-copying rules in one place. |

Calling SCC on an undirected model still returns an empty result. The UI explains that SCC requires a directed graph. Algorithm result structures are preserved; SCC gains an optional keyword argument.

## 2. Playback and Editing State Changes

| Original Issue or Trigger | Change | Rationale |
| --- | --- | --- |
| Adding nodes or edges during traversal left the old steps available for reuse. | Reset playback and results after a successful edit. | Prevent the edited graph from being displayed with outdated traversal data. |
| Changing the starting node could reuse steps computed from the previous node. | Reset traversal state when the starting-node selection changes. | Keep the selected starting node and actual traversal consistent. |
| Rebuilding the starting-node list after adding a node selected the first item again. | Preserve the selected node ID and block signals while rebuilding the list. | Keep the user's starting-node selection when nodes are added. |
| Selecting `Step` left automatic playback running. | Stop the timer before advancing manually. | Ensure a request for one step does not continue advancing automatically. |
| Selecting `Run` after completion left playback at the final step. | Recompute the steps and restart completed runs. | Allow the same graph to be explored again. |
| Playback remained active until another timer tick after displaying the final step. | Stop immediately after applying the final step. | Keep the displayed state, `running` flag, and timer consistent. |
| Resetting a run left the SCC group map populated. | Clear the group map and model traversal metadata. | Prevent previous component information from carrying into later runs. |
| Resetting edge colors also turned directed edges gray. | Restore each edge through its `update_style()` method. | Restore the default red appearance of directed edges. |
| The selected algorithm was inferred from the beginning of its displayed name. | Store an internal algorithm identifier in the combo box item data. | Allow display labels to change without changing algorithm selection behavior. |
| Node creation was duplicated across the button, double-click handler, and sample graph. | Reuse `add_node_at()` for all three paths. | Apply the same state updates regardless of how a node is created. |
| Closing the window did not explicitly stop the animation timer. | Stop playback in `closeEvent()`. | Align the animation's lifetime with the window's lifetime. |

`Run` resumes a paused traversal and restarts a completed traversal. `Step` does not automatically restart after completion.

## 3. Graphics and Input Changes

The UI now starts with a directed sample graph and restores directed mode after `Clear`. In Edge Mode, the arrow points from the first clicked node to the second, and the algorithms follow that same direction. To create an undirected graph, select `Clear` and disable `Directed` before adding edges.

| Original Issue or Trigger | Change | Rationale |
| --- | --- | --- |
| `itemChange()` handled position changes, but the notification flag was not enabled. | Enable `ItemSendsGeometryChanges`. | Ensure moving a node actually triggers edge-coordinate updates. |
| The text item over a node could receive mouse input. | Pass mouse presses through the label to its parent node. | Make clicking the node's label work for starting-node selection and edge creation. |
| Edge Mode clicks could also invoke the default dragging behavior. | Accept handled Edge Mode clicks without invoking the default handler. | Reduce conflicts between connecting nodes and moving them. |
| Overlapping nodes could display a line or arrow through their centers. | Hide the edge when there is no visible gap between the nodes. | Avoid misleading edge geometry when nodes overlap. |
| Edge endpoints assumed that nodes shared the edge's coordinate system. | Convert coordinates with `mapFromItem()`. | Explicitly map node positions into the edge's coordinate system. |
| Ctrl plus a horizontal wheel event could zoom out even with no vertical delta. | Change zoom only when the vertical wheel delta is nonzero. | Avoid treating horizontal scrolling as a zoom-out gesture. |
| Right-button double-clicks could also create nodes. | Restrict node creation to left-button double-clicks. | Keep graph editing consistent with the documented mouse controls. |
| Small windows or long results could hide the lower controls. | Add a scrollable control panel and wrap result labels. | Keep controls and text accessible as the results grow. |

Movement notifications and drawing bounds were checked against the [official Qt QGraphicsItem documentation](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QGraphicsItem.html). Receiving `ItemPositionHasChanged` requires `ItemSendsGeometryChanges`. The unnecessary `prepareGeometryChange()` call in `EdgeItem.set_directed()` was removed: in the current implementation, the direction flag itself does not change the bounding rectangle, and Qt's setters handle line and pen changes.

`main.py` now returns the application's exit code. `ui_theme.py` explicitly defines selection background and text colors. The misspelled `current_alogo` field and SCC console output from the UI were removed. The model's existing helper for printing numeric SCC groups remains available.

## 4. Validation Results

The previous validation runs used Windows, Python 3.13.14, PySide6 6.12.0, and the standard library's `unittest` framework.

| Check | Result |
| --- | --- |
| 17 model and algorithm regression tests | All passed. |
| 21 integration tests using real Qt objects and mouse events | All passed. |
| Syntax compilation of all Python files | Passed. |
| Application entry point and Qt event loop startup/shutdown | Completed successfully. |
| Rendering the default window and DFS results with Qt | Inspected. |

The regression suite was also applied to the original implementation. It reproduced eight assertion failures and two errors in the model tests, plus 15 assertion failures in the GUI tests. Some tests cover newly specified API contracts and the new snapshot option, so these counts do not represent the number of independent bugs.

SCC results were compared against mutual reachability computed with a Floyd–Warshall-style closure on 40 random directed graphs. Long-graph checks used a path and a cycle with 100 more nodes than Python's recursion limit. GUI tests ran with the `offscreen` platform; they do not replace extended manual testing on the user's desktop.

## 5. Compatibility Notes

Code that uses the model directly should account for these changes:

- `add_edge()` now returns a success `bool` instead of `None`. Missing endpoints and self-loops raise `ValueError`.
- Changing direction with `set_directed()` while edges exist raises `ValueError`. This applies the UI's existing restriction to the model as well.
- Calling `topo_steps()` on an undirected graph returns `([], False)`. For a cyclic directed graph, every step's `order` is empty.
- Starting BFS or requesting a traversal from an invalid starting node clears previous DFS/SCC metadata.
- The controller's internal SCC display method is now `display_scc_groups()`. Its UI functionality is preserved.

See the [User Guide](README.md) for dependencies, validation commands, and remaining limitations.
