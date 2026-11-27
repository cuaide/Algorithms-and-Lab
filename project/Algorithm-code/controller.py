"""Coordinate graph editing, traversal snapshots, and animation controls."""

from PySide6 import QtCore, QtGui, QtWidgets

from graph_model import GraphModel, make_step
from graphics_items import NodeItem, EdgeItem
from graph_view import GraphView


ALGORITHMS = (
    ("BFS (Queue)", "BFS", "Queue"),
    ("DFS (Stack + Edge Types)", "DFS", "Stack"),
    ("Topological Sort", "TOPO", "Stack (DFS for Topo)"),
    ("SCC", "SCC", "Current SCC"),
)


class GraphExplorerWindow(QtWidgets.QMainWindow):
    DEFAULT_DIRECTED = True

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Graph Explorer — BFS, DFS, Topo, SCC (PySide6)")
        self.resize(1100, 700)

        # Core model (no Qt)
        self.model = GraphModel()
        self.model.set_directed(self.DEFAULT_DIRECTED)

        # Scene items
        self.nodes: list[NodeItem] = []
        self.edges: list[EdgeItem] = []

        # Traversal/animation
        self.steps = []
        self.step_index = 0
        self.running = False
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.advance_step)
        self.current_algo = ""
        self.scc_group_map: dict[int, int] = {}

        # Edge-creation mode
        self.edge_mode = False
        self.pending_node: NodeItem | None = None

        self.setup_ui()
        self.seed_demo_graph()

    def setup_ui(self):
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        layout = QtWidgets.QHBoxLayout(central)

        self.left_panel = QtWidgets.QWidget()
        self.left_panel.setMinimumWidth(280)
        left_layout = QtWidgets.QVBoxLayout(self.left_panel)
        left_layout.setContentsMargins(10, 10, 10, 10)
        left_layout.setSpacing(10)

        title_label = QtWidgets.QLabel(
            "Graph Explorer — "
            "<span style='color:#22d3ee'>BFS</span>, "
            "<span style='color:#a78bfa'>DFS</span>, "
            "<span style='color:#f97316'>Topo</span>, "
            "<span style='color:#4ade80'>SCC</span>"
        )
        title_label.setTextFormat(QtCore.Qt.RichText)
        title_label.setWordWrap(True)
        font = title_label.font()
        font.setPointSize(12)
        font.setBold(True)
        title_label.setFont(font)
        left_layout.addWidget(title_label)

        # --- Card 1: Graph controls ---
        card1 = QtWidgets.QGroupBox("Graph")
        card1_layout = QtWidgets.QVBoxLayout(card1)

        # Row1: Add node + count
        row1 = QtWidgets.QHBoxLayout()
        self.add_node_btn = QtWidgets.QPushButton("➕ Add Node")
        self.add_node_btn.clicked.connect(self.add_node)
        self.node_count_label = QtWidgets.QLabel("0")
        self.node_count_label.setStyleSheet(
            "background:#0a1427; border:1px solid #223152;"
            "border-radius:999px; padding:2px 8px; color:#64748b;"
        )
        row1.addWidget(self.add_node_btn)
        row1.addWidget(self.node_count_label)
        card1_layout.addLayout(row1)

        # Row2: Edge mode + Directed
        row2 = QtWidgets.QHBoxLayout()
        self.edge_mode_btn = QtWidgets.QPushButton("🔗 Edge Mode: Off")
        self.edge_mode_btn.setCheckable(True)
        self.edge_mode_btn.toggled.connect(self.toggle_edge_mode)
        row2.addWidget(self.edge_mode_btn)

        self.directed_checkbox = QtWidgets.QCheckBox("Directed")
        self.directed_checkbox.setChecked(self.model.directed)
        self.directed_checkbox.setToolTip(
            "Show arrows from the first clicked node to the second.\n"
            "Clear the graph before changing this setting."
        )
        self.directed_checkbox.stateChanged.connect(self.on_directed_changed)
        row2.addWidget(self.directed_checkbox)

        row2.addStretch()
        card1_layout.addLayout(row2)

        # Row3: Clear + Reset
        row3 = QtWidgets.QHBoxLayout()
        self.clear_btn = QtWidgets.QPushButton("🧹 Clear")
        self.clear_btn.clicked.connect(self.clear_all)
        self.reset_btn = QtWidgets.QPushButton("↩ Reset Run")
        self.reset_btn.clicked.connect(self.reset_run)
        row3.addWidget(self.clear_btn)
        row3.addWidget(self.reset_btn)
        card1_layout.addLayout(row3)

        tip_label = QtWidgets.QLabel(
            "Tip:\n"
            "- Drag nodes to reposition\n"
            "- Double-click empty area to add a node\n"
            "- Edge Mode: click source, then target\n"
            "- Directed: source → target arrows"
        )
        tip_label.setStyleSheet("color:#64748b; font-size:11px;")
        card1_layout.addWidget(tip_label)

        left_layout.addWidget(card1)

        # --- Card 2: Traversal controls ---
        card2 = QtWidgets.QGroupBox("Traversal")
        card2_layout = QtWidgets.QVBoxLayout(card2)

        # Algorithm
        algo_row = QtWidgets.QHBoxLayout()
        algo_row.addWidget(QtWidgets.QLabel("Algorithm:"))
        self.algo_combo = QtWidgets.QComboBox()
        for title, algorithm, _ in ALGORITHMS:
            self.algo_combo.addItem(title, algorithm)
        self.algo_combo.currentIndexChanged.connect(self.algo_changed)
        algo_row.addWidget(self.algo_combo)
        card2_layout.addLayout(algo_row)

        # Start node
        start_row = QtWidgets.QHBoxLayout()
        self.start_label = QtWidgets.QLabel("Start node:")
        start_row.addWidget(self.start_label)
        self.start_combo = QtWidgets.QComboBox()
        self.start_combo.currentIndexChanged.connect(self.on_start_changed)
        start_row.addWidget(self.start_combo)
        card2_layout.addLayout(start_row)

        # Run / Step / Pause
        btn_row = QtWidgets.QHBoxLayout()
        self.run_btn = QtWidgets.QPushButton("▶ Run")
        self.run_btn.clicked.connect(self.start_run)
        self.step_btn = QtWidgets.QPushButton("⏭ Step")
        self.step_btn.clicked.connect(self.step_forward)
        self.pause_btn = QtWidgets.QPushButton("⏸ Pause")
        self.pause_btn.clicked.connect(self.stop_run)
        btn_row.addWidget(self.run_btn)
        btn_row.addWidget(self.step_btn)
        btn_row.addWidget(self.pause_btn)
        card2_layout.addLayout(btn_row)

        # Speed slider
        speed_row = QtWidgets.QHBoxLayout()
        speed_row.addWidget(QtWidgets.QLabel("Speed:"))
        self.speed_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.speed_slider.setMinimum(200)
        self.speed_slider.setMaximum(1500)
        self.speed_slider.setValue(700)
        self.speed_slider.valueChanged.connect(self.update_speed_label)
        speed_row.addWidget(self.speed_slider)
        self.speed_label = QtWidgets.QLabel("700 ms")
        speed_row.addWidget(self.speed_label)
        card2_layout.addLayout(speed_row)

        left_layout.addWidget(card2)

        # --- Card 3: Status ---
        card3 = QtWidgets.QGroupBox("Status")
        card3_layout = QtWidgets.QVBoxLayout(card3)

        self.queue_title_label = QtWidgets.QLabel("Queue")
        card3_layout.addWidget(self.queue_title_label)

        self.queue_label = QtWidgets.QLabel("")
        self.queue_label.setStyleSheet("color:#e5e7eb;")
        card3_layout.addWidget(self.queue_label)

        card3_layout.addWidget(QtWidgets.QLabel("Visited:"))
        self.visited_label = QtWidgets.QLabel("")
        self.visited_label.setStyleSheet("color:#93c5fd;")
        card3_layout.addWidget(self.visited_label)

        card3_layout.addWidget(QtWidgets.QLabel("Traversal Order:"))
        self.order_label = QtWidgets.QLabel("")
        self.order_label.setStyleSheet("color:#e5e7eb;")
        card3_layout.addWidget(self.order_label)

        self.scc_groups_title = QtWidgets.QLabel("SCC Groups:")
        self.scc_groups_title.setStyleSheet("margin-top:8px; color:#9ca3af;")
        card3_layout.addWidget(self.scc_groups_title)

        self.scc_groups_label = QtWidgets.QLabel("")
        self.scc_groups_label.setStyleSheet("color:#bbf7d0; font-size:11px;")
        self.scc_groups_label.setWordWrap(True)
        card3_layout.addWidget(self.scc_groups_label)

        # Edge types (DFS / Topo)
        edge_title = QtWidgets.QLabel("Edge Types (DFS / Topo):")
        edge_title.setStyleSheet("margin-top:8px; color:#9ca3af;")
        card3_layout.addWidget(edge_title)

        self.edge_label_tree = QtWidgets.QLabel("")
        self.edge_label_tree.setStyleSheet("color:#4ade80; font-size:11px;")
        card3_layout.addWidget(self.edge_label_tree)

        self.edge_label_back = QtWidgets.QLabel("")
        self.edge_label_back.setStyleSheet("color:#f97316; font-size:11px;")
        card3_layout.addWidget(self.edge_label_back)

        self.edge_label_forward = QtWidgets.QLabel("")
        self.edge_label_forward.setStyleSheet("color:#3b82f6; font-size:11px;")
        card3_layout.addWidget(self.edge_label_forward)

        self.edge_label_cross = QtWidgets.QLabel("")
        self.edge_label_cross.setStyleSheet("color:#e5e7eb; font-size:11px;")
        card3_layout.addWidget(self.edge_label_cross)

        for label in (
            self.queue_label, self.visited_label, self.order_label,
            self.edge_label_tree, self.edge_label_back,
            self.edge_label_forward, self.edge_label_cross,
        ):
            label.setWordWrap(True)
        left_layout.addWidget(card3)

        # Keyboard hint
        hint = QtWidgets.QLabel(
            "Keyboard:\n"
            "N = add node · E = edge mode\n"
            "R = run · S = step · Space = pause/run"
        )
        hint.setStyleSheet("color:#64748b; font-size:11px;")
        left_layout.addWidget(hint)

        left_layout.addStretch()

        # Shortcuts
        self.sc_add_node = QtGui.QShortcut(QtGui.QKeySequence("N"), self)
        self.sc_add_node.activated.connect(self.add_node)

        self.sc_edge_mode = QtGui.QShortcut(QtGui.QKeySequence("E"), self)
        self.sc_edge_mode.activated.connect(self.shortcut_edge_mode)

        self.sc_run = QtGui.QShortcut(QtGui.QKeySequence("R"), self)
        self.sc_run.activated.connect(self.start_run)

        self.sc_step = QtGui.QShortcut(QtGui.QKeySequence("S"), self)
        self.sc_step.activated.connect(self.step_forward)

        self.sc_space = QtGui.QShortcut(QtGui.QKeySequence("Space"), self)
        self.sc_space.activated.connect(self.toggle_play_pause)

        # Right side: scene + view
        self.scene = QtWidgets.QGraphicsScene(self)
        self.scene.setSceneRect(0, 0, 800, 600)

        self.view = GraphView(self.scene, controller=self)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(320)
        scroll.setWidget(self.left_panel)
        layout.addWidget(scroll)
        layout.addWidget(self.view, stretch=1)

    # ------------- keyboard helpers -------------

    def shortcut_edge_mode(self):
        """Toggle edge mode from the 'E' shortcut."""
        self.edge_mode_btn.setChecked(not self.edge_mode_btn.isChecked())

    def toggle_play_pause(self):
        """Space key: toggle animation."""
        if self.running:
            self.stop_run()
        else:
            self.start_run()

    # ------------- graph ops -------------

    def next_label(self) -> str:
        idx = len(self.nodes)
        base = chr(ord("A") + (idx % 26))
        suffix = (idx // 26) or ""
        return f"{base}{suffix}"

    def add_node(self):
        x = 150 + len(self.nodes) * 50
        self.add_node_at(x, 200)

    def add_node_at(self, x: float, y: float) -> NodeItem:
        """Add node at the given scene position (for double-click)."""
        node_id = self.model.add_node()
        label = self.next_label()
        node = NodeItem(node_id, label, self, x, y)
        self.nodes.append(node)
        self.scene.addItem(node)
        self.reset_run()
        self.update_node_ui()
        self.update_scene_rect()
        return node

    def add_edge_between(self, a: NodeItem, b: NodeItem):
        if a is b:
            return
        if not self.model.add_edge(a.id, b.id):
            return
        self.reset_run()

        edge = EdgeItem(a, b, directed=self.model.directed)
        self.scene.addItem(edge)
        self.edges.append(edge)
        a.add_edge(edge)
        b.add_edge(edge)
        edge.update_position()
        self.update_scene_rect()

    def clear_all(self):
        self.stop_run()
        self.model.clear()
        self.model.set_directed(self.DEFAULT_DIRECTED)

        self.pending_node = None
        self.scene.clear()
        self.edges.clear()
        self.nodes.clear()

        self.edge_mode = False
        self.edge_mode_btn.setChecked(False)
        blocker = QtCore.QSignalBlocker(self.directed_checkbox)
        self.directed_checkbox.setChecked(self.model.directed)
        del blocker
        self.update_node_ui()
        self.reset_run()
        self.update_scene_rect()

    def update_node_ui(self):
        selected_id = self.start_combo.currentData()
        self.node_count_label.setText(str(len(self.nodes)))
        blocker = QtCore.QSignalBlocker(self.start_combo)
        self.start_combo.clear()
        for n in self.nodes:
            self.start_combo.addItem(n.label, n.id)
        selected_index = self.start_combo.findData(selected_id)
        if selected_index >= 0:
            self.start_combo.setCurrentIndex(selected_index)
        del blocker

    def on_start_changed(self, index: int):
        if self.algo_combo.currentData() in ("BFS", "DFS"):
            self.reset_run()

    def on_directed_changed(self, state):
        flag = self.directed_checkbox.isChecked()
        if self.edges and flag != self.model.directed:
            QtWidgets.QMessageBox.warning(
                self,
                "Graph Mode Locked",
                (
                    "You cannot switch between directed and undirected while "
                    "the graph already has edges.\n\n"
                    "Please click '🧹 Clear' to reset the graph first, then "
                    "choose the desired mode before adding edges."
                ),
            )

            blocker = QtCore.QSignalBlocker(self.directed_checkbox)
            self.directed_checkbox.setChecked(self.model.directed)
            del blocker
            return
        self.model.set_directed(flag)

        for e in self.edges:
            e.set_directed(flag)
        self.reset_run()

    def toggle_edge_mode(self, checked: bool):
        """Enable/disable edge mode button."""
        self.edge_mode = checked
        self.pending_node = None
        self.edge_mode_btn.setText(
            "🔗 Edge Mode: On" if checked else "🔗 Edge Mode: Off"
        )

    def handle_node_clicked(self, node: NodeItem, event):
        if event.button() != QtCore.Qt.LeftButton:
            return
        if self.edge_mode:
            if self.pending_node is None:
                self.pending_node = node
            else:
                if self.pending_node != node:
                    self.add_edge_between(self.pending_node, node)
                self.pending_node = None
                self.edge_mode_btn.setChecked(False)
        else:
            idx = self.start_combo.findText(node.label)
            if idx >= 0:
                self.start_combo.setCurrentIndex(idx)

    # ------------- traversal -------------

    def reset_edge_type_ui(self):
        self.edge_label_tree.setText("")
        self.edge_label_back.setText("")
        self.edge_label_forward.setText("")
        self.edge_label_cross.setText("")
        self.reset_edge_styles()

    def reset_edge_styles(self):
        for e in self.edges:
            e.update_style()

    def update_edge_type_ui(self):
        m = self.model

        def fmt(edge_list):
            if not edge_list:
                return "—"
            return ", ".join(
                f"{self.label_of(u)}→{self.label_of(v)}"
                for (u, v) in edge_list
            )

        self.edge_label_tree.setText(f"Tree: {fmt(m.tree_edges)}")
        self.edge_label_back.setText(f"Back: {fmt(m.back_edges)}")
        self.edge_label_forward.setText(f"Forward: {fmt(m.forward_edges)}")
        self.edge_label_cross.setText(f"Cross: {fmt(m.cross_edges)}")

        # recolor edges
        self.reset_edge_styles()

        edge_map: dict[tuple[int, int], EdgeItem] = {}
        for e in self.edges:
            u, v = e.source.id, e.target.id
            edge_map[(u, v)] = e
            if not self.model.directed:
                edge_map[(v, u)] = e

        def color_edges(edge_list, color_hex: str, width: int = 3):
            pen = QtGui.QPen(QtGui.QColor(color_hex), width)
            for (u, v) in edge_list:
                item = edge_map.get((u, v))
                if item is not None:
                    item.setPen(pen)

        color_edges(m.tree_edges, "#22c55e")
        color_edges(m.back_edges, "#f97316")
        color_edges(m.forward_edges, "#3b82f6")
        color_edges(m.cross_edges, "#e5e7eb")

    def reset_run(self):
        """Stop animation and clear traversal UI / node state."""
        self.stop_run()
        self.steps = []
        self.step_index = 0
        self.current_algo = ""
        self.scc_group_map.clear()
        self.model.reset_traversal()
        self.queue_title_label.setText(
            ALGORITHMS[self.algo_combo.currentIndex()][2]
        )
        self.queue_label.setText("")
        self.visited_label.setText("")
        self.order_label.setText("")
        self.scc_groups_label.setText("")
        self.reset_edge_type_ui()
        for n in self.nodes:
            n.set_state(visited=False, in_struct=False, current=False)

    def label_of(self, node_id: int) -> str:
        for n in self.nodes:
            if n.id == node_id:
                return n.label
        return "?"

    def algo_changed(self, index: int):
        enable_start = self.algo_combo.currentData() in ("BFS", "DFS")
        self.start_combo.setEnabled(enable_start)
        self.start_label.setEnabled(enable_start)
        self.reset_run()

    def display_scc_groups(self, group_map):
        groups: dict[int, list[str]] = {}
        for node_id, gid in group_map.items():
            if gid not in groups:
                groups[gid] = []
            groups[gid].append(self.label_of(node_id))

        if not groups:
            self.scc_groups_label.setText("—")
            return

        lines = []
        for gid in sorted(groups.keys()):
            labels = ", ".join(sorted(groups[gid]))
            line = f"Group {gid}: {labels}"
            lines.append(line)

        self.scc_groups_label.setText("\n".join(lines))

    def run_once(self):
        self.reset_run()
        if not self.nodes:
            return

        self.current_algo = self.algo_combo.currentData()

        if self.current_algo == "TOPO":
            if not self.model.directed:
                QtWidgets.QMessageBox.warning(
                    self, "Topological Sort",
                    "Topological sort is only defined for directed graphs.\n"
                    "Please enable the 'Directed' checkbox."
                )
                return
            self.queue_title_label.setText("Stack (DFS for Topo)")
            steps, is_dag = self.model.topo_steps()
            if not is_dag:
                self.update_edge_type_ui()
                QtWidgets.QMessageBox.warning(
                    self, "Topological Sort",
                    "The graph is not a DAG (contains a cycle), "
                    "so no topological order exists."
                )
                return
            self.steps = steps

            self.update_edge_type_ui()
            if self.steps:
                self.apply_step(0)
            return

        if self.current_algo == "SCC":
            if not self.model.directed:
                QtWidgets.QMessageBox.warning(
                    self, "SCC (Kosaraju)",
                    "Strongly Connected Components are defined on directed graphs.\n"
                    "Please enable the 'Directed' checkbox."
                )
                return

            self.queue_title_label.setText("Current SCC")

            _, sccs, group_map = self.model.scc_kosaraju(collect_steps=False)
            if not sccs:
                self.scc_groups_label.setText("—")
                return

            self.scc_group_map = group_map
            self.display_scc_groups(group_map)

            steps = [make_step(None, [], [], [])]

            visited_flat: list[int] = []
            for comp in sccs:
                visited_flat.extend(comp)
                steps.append(make_step(comp[0], comp, visited_flat, visited_flat))

            self.steps = steps
            if self.steps:
                self.apply_step(0)
            return

        if self.start_combo.count() == 0:
            return
        start_id = self.start_combo.currentData()
        if start_id is None:
            return

        if self.current_algo == "BFS":
            self.queue_title_label.setText("Queue")
            self.steps = self.model.bfs_steps(start_id)
        else:  # DFS
            self.queue_title_label.setText("Stack")
            self.steps = self.model.dfs_steps(start_id)
            # dfs_steps collects edge types
            self.update_edge_type_ui()

        if self.steps:
            self.apply_step(0)

    def apply_step(self, idx: int):
        if not self.steps:
            return

        idx = max(0, min(idx, len(self.steps) - 1))
        step = self.steps[idx]
        self.step_index = idx

        current_id = step["current"]
        struct_ids = set(step["struct"])
        visited_ids = set(step["visited"])

        # Status labels use generic names, but semantics vary:
        # - BFS: struct = queue
        # - DFS: struct = stack
        # - TOPO: struct = DFS stack
        # - SCC: struct = nodes in current component
        self.queue_label.setText(
            " ".join(self.label_of(i) for i in step["struct"])
        )
        self.visited_label.setText(
            " ".join(self.label_of(i) for i in step["visited"])
        )
        self.order_label.setText(
            " → ".join(self.label_of(i) for i in step["order"])
        )

        for n in self.nodes:
            n.set_state(
                visited=n.id in visited_ids,
                in_struct=n.id in struct_ids,
                current=(n.id == current_id),
            )

    # ------------- animation -------------

    def update_speed_label(self):
        val = self.speed_slider.value()
        self.speed_label.setText(f"{val} ms")
        if self.running:
            self.timer.setInterval(val)

    def start_run(self):
        if not self.steps or self.step_index == len(self.steps) - 1:
            self.run_once()
        if not self.steps:
            return
        self.running = True
        self.timer.setInterval(self.speed_slider.value())
        self.timer.start()

    def stop_run(self):
        self.running = False
        self.timer.stop()

    def advance_step(self):
        if not self.steps:
            self.stop_run()
            return
        if self.step_index < len(self.steps) - 1:
            self.step_index += 1
            self.apply_step(self.step_index)
        if self.step_index >= len(self.steps) - 1:
            self.stop_run()

    def step_forward(self):
        self.stop_run()
        if not self.steps:
            self.run_once()
        if self.steps and self.step_index < len(self.steps) - 1:
            self.step_index += 1
            self.apply_step(self.step_index)

    # ------------- demo graph -------------

    def seed_demo_graph(self):
        a = self.add_node_at(220, 180)
        b = self.add_node_at(380, 140)
        c = self.add_node_at(300, 280)
        d = self.add_node_at(500, 200)
        e = self.add_node_at(460, 320)

        self.add_edge_between(a, b)
        self.add_edge_between(a, c)
        self.add_edge_between(b, d)
        self.add_edge_between(c, d)
        self.add_edge_between(c, e)

        self.update_node_ui()
        if self.start_combo.count() > 0:
            self.start_combo.setCurrentIndex(0)

    def closeEvent(self, event: QtGui.QCloseEvent):
        self.stop_run()
        super().closeEvent(event)

    def update_scene_rect(self):
        if not self.scene.items():
            self.scene.setSceneRect(0, 0, 800, 600)
            return

        rect = self.scene.itemsBoundingRect()
        margin = 100
        rect = rect.adjusted(-margin, -margin, margin, margin)
        self.scene.setSceneRect(rect)
