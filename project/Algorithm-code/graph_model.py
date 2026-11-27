from collections import deque
from collections.abc import Iterable
from typing import TypedDict


class TraversalStep(TypedDict):
    current: int | None
    struct: list[int]
    visited: list[int]
    order: list[int]


def make_step(
    current: int | None, structure: Iterable[int], visited: Iterable[int],
    order: Iterable[int],
) -> TraversalStep:

    return {
        "current": current,
        "struct": list(structure),
        "visited": sorted(visited),
        "order": list(order),
    }


class GraphModel:


    def __init__(self):
        self.directed = False
        self._next_id = 0
        self.nodes: set[int] = set()
        self.edges: list[tuple[int, int]] = []
        self.reset_traversal()

    def reset_traversal(self):

        self.discover: dict[int, int] = {}
        self.finish: dict[int, int] = {}
        self.tree_edges: list[tuple[int, int]] = []
        self.back_edges: list[tuple[int, int]] = []
        self.forward_edges: list[tuple[int, int]] = []
        self.cross_edges: list[tuple[int, int]] = []
        self.has_cycle = False
        self.scc_result: list[list[int]] = []

    def clear(self):
        self.directed = False
        self._next_id = 0
        self.nodes.clear()
        self.edges.clear()
        self.reset_traversal()

    def add_node(self) -> int:
        self._next_id += 1
        self.nodes.add(self._next_id)
        self.reset_traversal()
        return self._next_id

    def add_edge(self, u: int, v: int) -> bool:
        if u not in self.nodes or v not in self.nodes:
            raise ValueError("Both endpoints must exist in the graph.")
        if u == v:
            raise ValueError("Self-loops are not supported.")
        if (u, v) in self.edges or (not self.directed and (v, u) in self.edges):
            return False
        self.edges.append((u, v))
        self.reset_traversal()
        return True

    def set_directed(self, flag: bool):
        flag = bool(flag)
        if flag == self.directed:
            return
        if self.edges:
            raise ValueError("Clear all edges before changing graph direction.")
        self.directed = flag
        self.reset_traversal()

    def build_adj(self) -> dict[int, list[int]]:
        adj: dict[int, set[int]] = {nid: set() for nid in sorted(self.nodes)}
        for u, v in self.edges:
            adj[u].add(v)
            if not self.directed:
                adj[v].add(u)
        return {nid: sorted(neighbors) for nid, neighbors in adj.items()}

    def bfs_steps(self, start_id: int) -> list[TraversalStep]:
        self.reset_traversal()
        if start_id not in self.nodes:
            return []

        adj = self.build_adj()
        discovered = {start_id}
        visited: set[int] = set()
        order: list[int] = []
        queue = deque([start_id])
        steps = [make_step(None, queue, visited, order)]
        while queue:
            node = queue.popleft()
            visited.add(node)
            order.append(node)
            steps.append(make_step(node, queue, visited, order))
            for neighbor in adj[node]:
                if neighbor not in discovered:
                    discovered.add(neighbor)
                    queue.append(neighbor)
                    steps.append(make_step(node, queue, visited, order))
        return steps

    def _depth_first(
        self, adj: dict[int, list[int]], roots: Iterable[int], *,
        topological: bool = False, collect_steps: bool = True,
    ) -> tuple[list[TraversalStep], list[int]]:

        color = {nid: "white" for nid in adj}
        parent: dict[int, int] = {}
        self.discover = dict.fromkeys(adj, 0)
        self.finish = dict.fromkeys(adj, 0)
        visited: set[int] = set()
        order: list[int] = []
        finished: list[int] = []
        stack: list[tuple[int, int]] = []
        time = 0
        steps: list[TraversalStep] = []

        def record(current):
            if collect_steps:
                result_order = reversed(finished) if topological else order
                steps.append(make_step(current, (u for u, _ in stack), visited, result_order))

        if topological:
            record(None)
        for root in roots:
            if color[root] != "white":
                continue
            stack.append((root, 0))
            if not topological and not steps:
                record(None)
            while stack:
                node, index = stack[-1]
                if color[node] == "white":
                    time += 1
                    color[node] = "gray"
                    self.discover[node] = time
                    visited.add(node)
                    order.append(node)
                    record(node)

                if index < len(adj[node]):
                    neighbor = adj[node][index]
                    stack[-1] = (node, index + 1)
                    if not self.directed and neighbor == parent.get(node):
                        continue
                    if color[neighbor] == "white":
                        parent[neighbor] = node
                        self.tree_edges.append((node, neighbor))
                        stack.append((neighbor, 0))
                        if not topological:
                            record(node)
                    elif color[neighbor] == "gray":
                        self.back_edges.append((node, neighbor))
                        self.has_cycle = True
                    elif self.directed:
                        if self.discover[node] < self.discover[neighbor]:
                            self.forward_edges.append((node, neighbor))
                        else:
                            self.cross_edges.append((node, neighbor))
                    continue

                color[node] = "black"
                time += 1
                self.finish[node] = time
                finished.append(node)
                stack.pop()
                record(node)
        return steps, finished

    def dfs_steps(self, start_id: int) -> list[TraversalStep]:

        self.reset_traversal()
        if start_id not in self.nodes:
            return []
        steps, _ = self._depth_first(self.build_adj(), [start_id])
        return steps

    def topo_steps(self) -> tuple[list[TraversalStep], bool]:
        self.reset_traversal()
        if not self.directed:
            return [], False
        adj = self.build_adj()
        steps, _ = self._depth_first(adj, adj, topological=True)
        if self.has_cycle:
            # A cyclic graph's finishing order is not a topological ordering.
            for step in steps:
                step["order"] = []
        return steps, not self.has_cycle

    def scc_kosaraju(
        self, *, collect_steps: bool = True,
    ) -> tuple[list[TraversalStep], list[list[int]], dict[int, int]]:

        self.reset_traversal()
        if not self.directed:
            return [], [], {}

        adj = self.build_adj()
        _, finished = self._depth_first(adj, adj, collect_steps=False)
        reverse_adj: dict[int, list[int]] = {nid: [] for nid in adj}
        for node, neighbors in adj.items():
            for neighbor in neighbors:
                reverse_adj[neighbor].append(node)

        visited: set[int] = set()
        order: list[int] = []
        sccs: list[list[int]] = []
        group_map: dict[int, int] = {}
        steps: list[TraversalStep] = []
        stack: list[tuple[int, int]] = []

        def record(current):
            if collect_steps:
                steps.append(make_step(current, (u for u, _ in stack), visited, order))

        record(None)
        for root in reversed(finished):
            if root in visited:
                continue
            component: list[int] = []
            sccs.append(component)

            def enter(node):
                visited.add(node)
                component.append(node)
                group_map[node] = len(sccs)
                order.append(node)
                stack.append((node, 0))
                record(node)

            enter(root)
            while stack:
                node, index = stack[-1]
                if index < len(reverse_adj[node]):
                    neighbor = reverse_adj[node][index]
                    stack[-1] = (node, index + 1)
                    if neighbor not in visited:
                        enter(neighbor)
                else:
                    stack.pop()
                    record(node)

        self.scc_result = sccs
        return steps, sccs, group_map

    @staticmethod
    def print_scc_groups(sccs, group_map):
        print("=== SCC Groups ===")
        for group_id, component in enumerate(sccs, start=1):
            print(f"Group {group_id}: {sorted(component)}")
