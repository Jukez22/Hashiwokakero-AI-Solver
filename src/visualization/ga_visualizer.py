"""Live step-by-step GUI visualizer for the Hashiwokakero Genetic Algorithm."""

import time
import tkinter as tk
from tkinter import ttk
from typing import Any

from src.core.puzzle import Puzzle
from src.core.graph import PuzzleGraph, build_graph
from src.core.constraints import calculate_island_degrees
from src.algorithms.genetic_algorithm import GeneticAlgorithmSolver


SAMPLE_PUZZLES: dict[str, str] = {
    "Easy (5x5 - Basic)": """
5 5
2 - 4 - 2
- - - - -
1 - 3 - 1
- - - - -
- - 1 - -
""",
    "Crossing Test (5x5)": """
5 5
3 - 4 - 2
- - - - -
3 - - - 3
- - - - -
2 - 4 - 3
""",
    "Medium (7x7 - Multi-Crossing)": """
7 7
3 - - 3 - - 3
- - - - - - -
4 - 4 - - 3 -
- - - - - - -
- - 3 - - 4 4
- - - - - - -
3 - - 3 - - 3
""",
}


class StopVisualizationError(Exception):
    """Internal signal used to stop the GA loop cleanly from the UI."""


class HashiGAVisualizer:
    """Interactive Tkinter window that animates the GA solving process live."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Hashiwokakero - Live Genetic Algorithm Solver")
        self.root.geometry("980x640")
        self.root.minsize(860, 560)

        self.solver = GeneticAlgorithmSolver()
        self.is_running = False
        self.stop_requested = False

        self.current_puzzle: Puzzle | None = None
        self.current_graph: PuzzleGraph | None = None
        self.island_by_id: dict[int, Any] = {}

        # Tkinter control variables
        self.puzzle_var = tk.StringVar(value="Crossing Test (5x5)")
        self.selection_var = tk.StringVar(value="rank")
        self.crossover_var = tk.StringVar(value="uniform")
        self.mutation_var = tk.StringVar(value="random_reset")
        self.pop_size_var = tk.StringVar(value="80")
        self.max_gen_var = tk.StringVar(value="250")
        self.delay_ms_var = tk.IntVar(value=80)

        self.status_var = tk.StringVar(value="Ready. Press 'Start GA' to watch it solve.")
        self.stats_var = tk.StringVar(
            value="Gen: 0 | Fitness: 0.0000 | DegErr: - | Crossings: - | Components: -"
        )

        self._build_ui()
        self.load_selected_puzzle()
        self.root.protocol("WM_DELETE_WINDOW", self.on_window_close)

    def _build_ui(self) -> None:
        """Build the sidebar controls, live board canvas, and status bar."""
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Left Sidebar: Controls
        sidebar = ttk.LabelFrame(main_frame, text="GA Controls", padding=10)
        sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        ttk.Label(sidebar, text="Puzzle Instance:").pack(anchor=tk.W)
        puzzle_box = ttk.Combobox(
            sidebar,
            textvariable=self.puzzle_var,
            values=list(SAMPLE_PUZZLES.keys()),
            state="readonly",
            width=26,
        )
        puzzle_box.pack(fill=tk.X, pady=(2, 8))
        puzzle_box.bind("<<ComboboxSelected>>", self.on_puzzle_changed)

        ttk.Label(sidebar, text="Parent Selection:").pack(anchor=tk.W)
        ttk.Combobox(
            sidebar,
            textvariable=self.selection_var,
            values=["rank", "roulette", "tournament"],
            state="readonly",
        ).pack(fill=tk.X, pady=(2, 8))

        ttk.Label(sidebar, text="Crossover Method:").pack(anchor=tk.W)
        ttk.Combobox(
            sidebar,
            textvariable=self.crossover_var,
            values=["uniform", "single_point", "two_point"],
            state="readonly",
        ).pack(fill=tk.X, pady=(2, 8))

        ttk.Label(sidebar, text="Mutation Method:").pack(anchor=tk.W)
        ttk.Combobox(
            sidebar,
            textvariable=self.mutation_var,
            values=["random_reset", "step"],
            state="readonly",
        ).pack(fill=tk.X, pady=(2, 8))

        ttk.Label(sidebar, text="Population Size:").pack(anchor=tk.W)
        ttk.Entry(sidebar, textvariable=self.pop_size_var).pack(fill=tk.X, pady=(2, 8))

        ttk.Label(sidebar, text="Max Generations:").pack(anchor=tk.W)
        ttk.Entry(sidebar, textvariable=self.max_gen_var).pack(fill=tk.X, pady=(2, 8))

        ttk.Label(sidebar, text="Animation Delay (ms / gen):").pack(anchor=tk.W)
        delay_scale = ttk.Scale(
            sidebar,
            from_=10,
            to=400,
            variable=self.delay_ms_var,
            orient=tk.HORIZONTAL,
        )
        delay_scale.pack(fill=tk.X, pady=(2, 12))

        self.start_btn = ttk.Button(
            sidebar,
            text="Start GA (Live)",
            command=self.start_solving,
        )
        self.start_btn.pack(fill=tk.X, pady=(0, 6))

        self.stop_btn = ttk.Button(
            sidebar,
            text="Stop",
            command=self.request_stop,
            state=tk.DISABLED,
        )
        self.stop_btn.pack(fill=tk.X, pady=(0, 6))

        self.reset_btn = ttk.Button(
            sidebar,
            text="Reset Board",
            command=self.load_selected_puzzle,
        )
        self.reset_btn.pack(fill=tk.X, pady=(0, 12))

        # Color Legend
        legend = ttk.LabelFrame(sidebar, text="Color Legend", padding=8)
        legend.pack(fill=tk.X, side=tk.BOTTOM)
        ttk.Label(legend, text="Green Island: Exact bridges").pack(anchor=tk.W)
        ttk.Label(legend, text="White Island: Needs bridges").pack(anchor=tk.W)
        ttk.Label(legend, text="Red Island: Too many bridges").pack(anchor=tk.W)
        ttk.Label(legend, text="Blue Line: Valid bridge").pack(anchor=tk.W)
        ttk.Label(legend, text="Red Line: Crossing violation").pack(anchor=tk.W)

        # Right Panel: Stats + Board Canvas
        right_panel = ttk.Frame(main_frame)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        stats_label = ttk.Label(
            right_panel,
            textvariable=self.stats_var,
            font=("Consolas", 10, "bold"),
        )
        stats_label.pack(anchor=tk.W, pady=(0, 4))

        status_label = ttk.Label(
            right_panel,
            textvariable=self.status_var,
            font=("Segoe UI", 10),
        )
        status_label.pack(anchor=tk.W, pady=(0, 8))

        self.canvas = tk.Canvas(
            right_panel,
            bg="#f8fafc",
            highlightthickness=1,
            highlightbackground="#cbd5e1",
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", self.on_canvas_resize)

    def on_puzzle_changed(self, event: Any) -> None:
        """Reload the board when a new puzzle is selected from the dropdown."""
        if not self.is_running:
            self.load_selected_puzzle()

    def on_canvas_resize(self, event: Any) -> None:
        """Redraw the initial board if resized while idle."""
        if not self.is_running and self.current_graph is not None:
            self.draw_board({})

    def load_selected_puzzle(self) -> None:
        """Parse the selected puzzle and draw the empty board."""
        if self.is_running:
            return

        puzzle_name = self.puzzle_var.get()
        raw_text = SAMPLE_PUZZLES[puzzle_name]

        self.current_puzzle = Puzzle.from_problem(raw_text, case_id=puzzle_name)
        self.current_graph = build_graph(self.current_puzzle)

        self.island_by_id = {}
        for island in self.current_puzzle.islands:
            self.island_by_id[island.id] = island

        self.status_var.set(
            f"Loaded '{puzzle_name}' ({self.current_puzzle.rows}x{self.current_puzzle.cols}, "
            f"{len(self.current_puzzle.islands)} islands, {len(self.current_graph.edges)} candidate edges)."
        )
        self.stats_var.set(
            "Gen: 0 | Fitness: 0.0000 | DegErr: - | Crossings: - | Components: -"
        )
        self.draw_board({})

    def _find_crossing_edge_ids(self, assignments: dict[int, int]) -> set[int]:
        """Identify active edges involved in a crossing violation for red highlighting."""
        crossing_ids: set[int] = set()
        if self.current_graph is None:
            return crossing_ids

        for edge_a, edge_b in self.current_graph.crossing_pairs:
            if assignments.get(edge_a, 0) > 0 and assignments.get(edge_b, 0) > 0:
                crossing_ids.add(edge_a)
                crossing_ids.add(edge_b)
        return crossing_ids

    def draw_board(self, assignments: dict[int, int]) -> None:
        """Render the grid, active bridges, and colored islands on the Canvas."""
        if self.current_puzzle is None or self.current_graph is None:
            return

        self.canvas.delete("all")

        width = max(self.canvas.winfo_width(), 500)
        height = max(self.canvas.winfo_height(), 450)
        margin = 55

        usable_w = width - 2 * margin
        usable_h = height - 2 * margin

        cols_span = max(1, self.current_puzzle.cols - 1)
        rows_span = max(1, self.current_puzzle.rows - 1)
        step = min(usable_w / cols_span, usable_h / rows_span)

        board_w = step * cols_span
        board_h = step * rows_span
        offset_x = (width - board_w) / 2.0
        offset_y = (height - board_h) / 2.0

        # Draw faint grid reference dots
        for r in range(self.current_puzzle.rows):
            for c in range(self.current_puzzle.cols):
                cx = offset_x + c * step
                cy = offset_y + r * step
                self.canvas.create_oval(
                    cx - 2, cy - 2, cx + 2, cy + 2,
                    fill="#cbd5e1",
                    outline="",
                )

        crossing_edge_ids = self._find_crossing_edge_ids(assignments)

        # Draw bridges
        for edge in self.current_graph.edges:
            count = assignments.get(edge.id, 0)
            if count <= 0:
                continue

            island_a = self.island_by_id[edge.island_a]
            island_b = self.island_by_id[edge.island_b]

            x1 = offset_x + island_a.col * step
            y1 = offset_y + island_a.row * step
            x2 = offset_x + island_b.col * step
            y2 = offset_y + island_b.row * step

            line_color = "#dc2626" if edge.id in crossing_edge_ids else "#2563eb"

            if count == 1:
                self.canvas.create_line(
                    x1, y1, x2, y2,
                    fill=line_color,
                    width=3.5,
                )
            elif count == 2:
                gap = 5.0
                if edge.horizontal:
                    self.canvas.create_line(x1, y1 - gap, x2, y2 - gap, fill=line_color, width=3)
                    self.canvas.create_line(x1, y1 + gap, x2, y2 + gap, fill=line_color, width=3)
                else:
                    self.canvas.create_line(x1 - gap, y1, x2 - gap, y2, fill=line_color, width=3)
                    self.canvas.create_line(x1 + gap, y1, x2 + gap, y2, fill=line_color, width=3)

        # Compute current island degrees to color-code islands
        degrees = calculate_island_degrees(self.current_graph, assignments)
        radius = max(14.0, min(24.0, step * 0.30))
        font_size = max(10, int(radius * 0.65))

        for island in self.current_puzzle.islands:
            cx = offset_x + island.col * step
            cy = offset_y + island.row * step

            actual = degrees[island.id]
            required = island.required_bridges

            if actual == required:
                fill_color = "#16a34a"   # Green: satisfied
                text_color = "#ffffff"
            elif actual > required:
                fill_color = "#dc2626"   # Red: exceeded
                text_color = "#ffffff"
            else:
                fill_color = "#ffffff"   # White: incomplete
                text_color = "#0f172a"

            self.canvas.create_oval(
                cx - radius, cy - radius, cx + radius, cy + radius,
                fill=fill_color,
                outline="#1e293b",
                width=2.5,
            )
            self.canvas.create_text(
                cx, cy,
                text=str(required),
                fill=text_color,
                font=("Segoe UI", font_size, "bold"),
            )

    def on_generation_update(self, step_data: dict[str, Any]) -> None:
        """
        Callback invoked by GeneticAlgorithmSolver on every generation.
        Updates the canvas and stats live.
        """
        if self.stop_requested:
            raise StopVisualizationError()

        gen = step_data["generation"]
        fit = step_data["fitness"]
        avg_fit = step_data["avg_fitness"]
        violations = step_data["violations"]
        elapsed = step_data["elapsed_seconds"]

        self.stats_var.set(
            f"Gen: {gen} | Fitness: {fit:.4f} (Avg: {avg_fit:.4f}) | "
            f"DegErr: {violations['degree_violations']} | "
            f"Cross: {violations['crossings']} | "
            f"Comp: {violations['components']} | "
            f"Time: {elapsed:.2f}s"
        )

        self.draw_board(step_data["assignments"])
        self.root.update()

        # Responsive animation pause so Stop button stays clickable
        delay_seconds = self.delay_ms_var.get() / 1000.0
        end_wait = time.perf_counter() + delay_seconds
        while time.perf_counter() < end_wait:
            if self.stop_requested:
                raise StopVisualizationError()
            self.root.update()
            time.sleep(0.01)

    def start_solving(self) -> None:
        """Run GeneticAlgorithmSolver with live generation visualization."""
        if self.is_running or self.current_puzzle is None:
            return

        try:
            pop_size = int(self.pop_size_var.get())
            max_gen = int(self.max_gen_var.get())
        except ValueError:
            self.status_var.set("Error: Population Size and Max Generations must be integers.")
            return

        self.is_running = True
        self.stop_requested = False
        self.start_btn.config(state=tk.DISABLED)
        self.reset_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.status_var.set("Running Genetic Algorithm... Watch the bridges evolve!")

        config = {
            "population_size": pop_size,
            "max_generations": max_gen,
            "crossover_rate": 0.85,
            "mutation_rate": 0.08,
            "elitism_count": 2,
            "selection_method": self.selection_var.get(),
            "crossover_method": self.crossover_var.get(),
            "mutation_method": self.mutation_var.get(),
            "survivor_method": "generational",
            "snapshot_interval": 1,
            "record_snapshots": False,
            "on_generation": self.on_generation_update,
        }

        try:
            result = self.solver.solve(self.current_puzzle, config)
            self.draw_board(result.solution)

            if result.success:
                self.status_var.set(
                    f"SOLVED! {result.message} (Runtime: {result.runtime_seconds:.2f}s)"
                )
            else:
                self.status_var.set(
                    f"Finished without exact solution. {result.message}"
                )
        except StopVisualizationError:
            self.status_var.set("Stopped by user.")
        finally:
            self.is_running = False
            self.start_btn.config(state=tk.NORMAL)
            self.reset_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)

    def request_stop(self) -> None:
        """Signal the running GA loop to stop."""
        self.stop_requested = True

    def on_window_close(self) -> None:
        """Stop solver cleanly before closing the window."""
        self.stop_requested = True
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    HashiGAVisualizer(root)
    root.mainloop()


if __name__ == "__main__":
    main()