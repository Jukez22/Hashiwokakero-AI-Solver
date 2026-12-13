"""Genetic Algorithm UI components, technique selectors, and comparison charts."""

import time
import streamlit as st
import plotly.graph_objects as go

from src.algorithms.genetic_algorithm import GeneticAlgorithmSolver
from src.core.graph import build_graph
from src.core.constraints import calculate_island_degrees
from src.core.validator import validate_solution


SELECTION_METHODS = {
    "roulette": "Roulette Wheel",
    "rank": "Rank Selection",
    "tournament": "Tournament",
}

CROSSOVER_METHODS = {
    "single_point": "Single Point",
    "two_point": "Two Point",
}

MUTATION_METHODS = {
    "random_reset": "Random Reset",
    "step": "Step",
}

CHART_PALETTE = [
    "#67B7F7",
    "#54D69A",
    "#D6A84B",
    "#F08080",
    "#B794F4",
    "#F6AD55",
    "#4FD1C5",
    "#FC8181",
]


# =========================================================
# SESSION STATE (GA-ONLY KEYS)
# =========================================================

def init_ga_session_state():
    """Initialize GA-specific session state keys without touching existing ones."""
    defaults = {
        "ga_selection_method": "roulette",
        "ga_crossover_method": "single_point",
        "ga_population_size": 100,
        "ga_max_generations": 300,
        "ga_crossover_rate": 0.85,
        "ga_mutation_rate": 0.08,
        "ga_mutation_method": "random_reset",
        "ga_elitism_count": 2,
        "ga_tournament_size": 3,
        "ga_comparison_runs": {},
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    # Guard against old session values after removing non-syllabus options
    if st.session_state.ga_selection_method not in SELECTION_METHODS:
        st.session_state.ga_selection_method = "roulette"
    if st.session_state.ga_crossover_method not in CROSSOVER_METHODS:
        st.session_state.ga_crossover_method = "single_point"
    if st.session_state.ga_mutation_method not in MUTATION_METHODS:
        st.session_state.ga_mutation_method = "random_reset"


def _make_technique_label(selection: str, crossover: str) -> str:
    sel_name = SELECTION_METHODS.get(selection, selection)
    cross_name = CROSSOVER_METHODS.get(crossover, crossover)
    return f"{sel_name} | {cross_name}"


def _build_ga_config(
    selection_method: str | None = None,
    crossover_method: str | None = None,
    on_generation=None,
    snapshot_interval: int = 10,
    record_snapshots: bool = False,
) -> dict:
    pop_size = int(st.session_state.ga_population_size)
    elitism = min(int(st.session_state.ga_elitism_count), max(0, pop_size - 1))

    return {
        "population_size": pop_size,
        "max_generations": int(st.session_state.ga_max_generations),
        "crossover_rate": float(st.session_state.ga_crossover_rate),
        "mutation_rate": float(st.session_state.ga_mutation_rate),
        "elitism_count": elitism,
        "tournament_size": int(st.session_state.ga_tournament_size),
        "selection_method": selection_method or st.session_state.ga_selection_method,
        "crossover_method": crossover_method or st.session_state.ga_crossover_method,
        "mutation_method": st.session_state.ga_mutation_method,
        "survivor_method": "generational",
        "snapshot_interval": snapshot_interval,
        "record_snapshots": record_snapshots,
        "on_generation": on_generation,
    }


def _record_ga_run(puzzle_text: str, result) -> None:
    """Save a GA run under the current puzzle for technique comparison charts."""
    puzzle_key = puzzle_text.strip()
    if puzzle_key not in st.session_state.ga_comparison_runs:
        st.session_state.ga_comparison_runs[puzzle_key] = {}

    meta = result.metadata or {}
    sel = meta.get("selection_method", st.session_state.ga_selection_method)
    cross = meta.get("crossover_method", st.session_state.ga_crossover_method)

    label = _make_technique_label(sel, cross)

    st.session_state.ga_comparison_runs[puzzle_key][label] = {
        "label": label,
        "selection_method": sel,
        "crossover_method": cross,
        "success": result.success,
        "best_fitness": float(meta.get("best_fitness", 0.0)),
        "generations_run": int(meta.get("generations_run", 0)),
        "runtime_seconds": float(result.runtime_seconds),
        "evaluations": int(result.nodes_explored),
        "best_fitness_history": list(meta.get("best_fitness_history", [])),
        "avg_fitness_history": list(meta.get("avg_fitness_history", [])),
        "final_violations": dict(meta.get("final_violations", {})),
    }


# =========================================================
# LANDING PAGE GA SELECTORS
# =========================================================

def render_ga_landing_controls():
    """Render GA status badge and technique selectors on the landing page."""
    init_ga_session_state()

    st.markdown(
        """
        <div class="selection-note">
            <span class="status-pill">● AVAILABLE</span>
            &nbsp; Choose selection, crossover, mutation, and elitism settings for the genetic algorithm.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")

    sel_keys = list(SELECTION_METHODS.keys())
    cross_keys = list(CROSSOVER_METHODS.keys())

    col1, col2 = st.columns(2)

    with col1:
        selected_sel = st.selectbox(
            "Selection Technique",
            options=sel_keys,
            index=sel_keys.index(st.session_state.ga_selection_method),
            format_func=lambda k: SELECTION_METHODS[k],
            key="landing_ga_selection",
        )
        st.session_state.ga_selection_method = selected_sel

    with col2:
        selected_cross = st.selectbox(
            "Crossover Technique",
            options=cross_keys,
            index=cross_keys.index(st.session_state.ga_crossover_method),
            format_func=lambda k: CROSSOVER_METHODS[k],
            key="landing_ga_crossover",
        )
        st.session_state.ga_crossover_method = selected_cross

    mutation_keys = list(MUTATION_METHODS.keys())
    col3, col4 = st.columns(2)
    with col3:
        selected_mutation = st.selectbox(
            "Mutation Technique",
            options=mutation_keys,
            index=mutation_keys.index(st.session_state.ga_mutation_method),
            format_func=lambda k: MUTATION_METHODS[k],
            key="landing_ga_mutation",
        )
        st.session_state.ga_mutation_method = selected_mutation

    with col4:
        max_elitism = max(0, int(st.session_state.ga_population_size) - 1)
        selected_elitism = st.number_input(
            "Elitism Count",
            min_value=0,
            max_value=max_elitism,
            value=min(int(st.session_state.ga_elitism_count), max_elitism),
            step=1,
            key="landing_ga_elitism",
        )
        st.session_state.ga_elitism_count = int(selected_elitism)

    if selected_sel == "tournament":
        t_col, _ = st.columns([1, 3])
        with t_col:
            t_size = st.number_input(
                "Tournament Size (k)",
                min_value=2,
                max_value=20,
                value=int(st.session_state.ga_tournament_size),
                step=1,
                key="landing_ga_tournament_size",
            )
            st.session_state.ga_tournament_size = int(t_size)


# =========================================================
# SOLVER PAGE SIDEBAR (GA ONLY)
# =========================================================

def render_ga_sidebar_settings() -> float:
    """Render GA-specific sidebar controls and return animation speed."""
    init_ga_session_state()

    st.markdown("## Genetic Settings")
    st.caption("Techniques & hyperparameters")

    sel_keys = list(SELECTION_METHODS.keys())
    cross_keys = list(CROSSOVER_METHODS.keys())

    selection = st.selectbox(
        "Selection Technique",
        options=sel_keys,
        index=sel_keys.index(st.session_state.ga_selection_method),
        format_func=lambda k: SELECTION_METHODS[k],
        key="sidebar_ga_selection",
    )

    tournament_size = int(st.session_state.ga_tournament_size)
    if selection == "tournament":
        tournament_size = int(
            st.number_input(
                "Tournament Size (k)",
                min_value=2,
                max_value=20,
                value=tournament_size,
                step=1,
                key="sidebar_ga_tournament_size",
            )
        )

    crossover = st.selectbox(
        "Crossover Technique",
        options=cross_keys,
        index=cross_keys.index(st.session_state.ga_crossover_method),
        format_func=lambda k: CROSSOVER_METHODS[k],
        key="sidebar_ga_crossover",
    )

    mutation_keys = list(MUTATION_METHODS.keys())
    mutation = st.selectbox(
        "Mutation Technique",
        options=mutation_keys,
        index=mutation_keys.index(st.session_state.ga_mutation_method),
        format_func=lambda k: MUTATION_METHODS[k],
        key="sidebar_ga_mutation",
    )

    st.divider()

    pop_size = int(
        st.number_input(
            "Population Size",
            min_value=10,
            max_value=1000,
            value=int(st.session_state.ga_population_size),
            step=10,
            key="sidebar_ga_pop_size",
        )
    )

    max_gens = int(
        st.number_input(
            "Max Generations",
            min_value=10,
            max_value=5000,
            value=int(st.session_state.ga_max_generations),
            step=50,
            key="sidebar_ga_max_gens",
        )
    )

    crossover_rate = float(
        st.slider(
            "Crossover Rate",
            min_value=0.0,
            max_value=1.0,
            value=float(st.session_state.ga_crossover_rate),
            step=0.05,
            key="sidebar_ga_cross_rate",
        )
    )

    mutation_rate = float(
        st.slider(
            "Mutation Rate",
            min_value=0.0,
            max_value=0.5,
            value=float(st.session_state.ga_mutation_rate),
            step=0.01,
            key="sidebar_ga_mut_rate",
        )
    )

    max_elitism = max(0, pop_size - 1)
    elitism_count = int(
        st.number_input(
            "Elitism Count",
            min_value=0,
            max_value=max_elitism,
            value=min(int(st.session_state.ga_elitism_count), max_elitism),
            step=1,
            key="sidebar_ga_elitism",
        )
    )

    animation_speed = float(
        st.slider(
            "Visualization Delay",
            min_value=0.0,
            max_value=1.0,
            value=0.03,
            step=0.01,
            key="solver_animation_speed",
        )
    )

    if st.button("Apply & Re-run GA", use_container_width=True, key="sidebar_ga_rerun"):
        st.session_state.ga_selection_method = selection
        st.session_state.ga_crossover_method = crossover
        st.session_state.ga_mutation_method = mutation
        st.session_state.ga_population_size = pop_size
        st.session_state.ga_max_generations = max_gens
        st.session_state.ga_crossover_rate = crossover_rate
        st.session_state.ga_mutation_rate = mutation_rate
        st.session_state.ga_elitism_count = elitism_count
        st.session_state.ga_tournament_size = tournament_size
        st.session_state.solver_result = None
        st.session_state.solver_error = None
        st.rerun()

    st.divider()
    st.caption(f"Algorithm: {st.session_state.selected_algorithm}")
    st.caption(f"Difficulty: {st.session_state.difficulty}")

    return animation_speed


# =========================================================
# LIVE GA EXECUTION
# =========================================================

def run_ga_solver_live(puzzle, draw_board_fn, animation_speed: float):
    """Execute GeneticAlgorithmSolver with live Plotly board updates."""
    init_ga_session_state()

    live_status = st.empty()
    live_board = st.empty()
    progress_area = st.empty()

    initial_figure = draw_board_fn(puzzle, {})
    live_board.plotly_chart(
        initial_figure,
        use_container_width=True,
        key="ga_initial_search_board",
    )

    live_step_counter = {"count": 0}
    max_gens = int(st.session_state.ga_max_generations)

    def on_generation_update(step_data):
        live_step_counter["count"] += 1
        gen = step_data["generation"]
        fit = step_data["fitness"]
        avg_fit = step_data["avg_fitness"]
        violations = step_data["violations"]
        elapsed = step_data["elapsed_seconds"]

        live_status.info(
            f"Generation {gen}/{max_gens}  |  "
            f"Selection: {SELECTION_METHODS[st.session_state.ga_selection_method]}  |  "
            f"Best Fitness: {fit:.4f}"
        )

        current_figure = draw_board_fn(puzzle, step_data["assignments"])
        live_board.plotly_chart(
            current_figure,
            use_container_width=True,
            key=f"ga_live_search_{live_step_counter['count']}",
        )

        with progress_area.container():
            st.caption("EVOLUTION PROGRESS")
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Generation", f"{gen} / {max_gens}")
            col2.metric("Best Fitness", f"{fit:.4f}")
            col3.metric("Degree Errors", f"{violations.get('degree_violations', 0)}")
            col4.metric(
                "Crossings / Comp",
                f"{violations.get('crossings', 0)} / {violations.get('components', 1)}",
            )
            st.caption(
                f"Average Fitness: {avg_fit:.4f}  |  Elapsed time: {elapsed:.2f} seconds"
            )

        if animation_speed > 0:
            time.sleep(animation_speed)

    try:
        with st.spinner("Evolving population..."):
            solver = GeneticAlgorithmSolver()
            config = _build_ga_config(
                on_generation=on_generation_update,
                snapshot_interval=10,
                record_snapshots=False,
            )
            result = solver.solve(puzzle, config=config)

        st.session_state.solver_result = result
        _record_ga_run(st.session_state.puzzle_text, result)

    except Exception as error:
        st.session_state.solver_error = str(error)

    st.rerun()


# =========================================================
# PLOTLY CHARTS (DARK THEME)
# =========================================================

def _apply_dark_chart_layout(fig: go.Figure, title: str, x_title: str, y_title: str, height: int = 360):
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color="#F3F6FC")),
        height=height,
        margin=dict(l=45, r=25, t=50, b=45),
        plot_bgcolor="#111B2D",
        paper_bgcolor="#111B2D",
        font=dict(color="#E5EAF0"),
        xaxis=dict(
            title=x_title,
            gridcolor="#263750",
            zerolinecolor="#263750",
        ),
        yaxis=dict(
            title=y_title,
            gridcolor="#263750",
            zerolinecolor="#263750",
        ),
        legend=dict(
            bgcolor="rgba(17,27,45,0.7)",
            bordercolor="#263750",
            borderwidth=1,
        ),
    )
    return fig


def draw_ga_convergence_chart(result) -> go.Figure:
    """Plot Best Fitness vs Avg Fitness across generations for the current GA run."""
    meta = result.metadata or {}
    best_hist = meta.get("best_fitness_history", [])
    avg_hist = meta.get("avg_fitness_history", [])
    generations = list(range(1, len(best_hist) + 1))

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=generations,
            y=best_hist,
            mode="lines",
            name="Best Fitness",
            line=dict(color="#67B7F7", width=2.8),
        )
    )
    if avg_hist:
        fig.add_trace(
            go.Scatter(
                x=generations,
                y=avg_hist,
                mode="lines",
                name="Average Fitness",
                line=dict(color="#D6A84B", width=2, dash="dash"),
            )
        )

    _apply_dark_chart_layout(
        fig,
        title="Fitness Progression (Current Run)",
        x_title="Generation",
        y_title="Fitness",
        height=340,
    )
    fig.update_yaxes(range=[0, 1.05])
    return fig


def draw_ga_comparison_convergence_chart(runs: dict) -> go.Figure:
    """Overlay Best Fitness convergence curves for all compared GA techniques."""
    fig = go.Figure()

    for idx, (label, run) in enumerate(runs.items()):
        history = run.get("best_fitness_history", [])
        if not history:
            continue
        color = CHART_PALETTE[idx % len(CHART_PALETTE)]
        fig.add_trace(
            go.Scatter(
                x=list(range(1, len(history) + 1)),
                y=history,
                mode="lines",
                name=label,
                line=dict(color=color, width=2.6),
            )
        )

    _apply_dark_chart_layout(
        fig,
        title="Technique Comparison — Best Fitness Over Generations",
        x_title="Generation",
        y_title="Best Fitness",
        height=400,
    )
    fig.update_yaxes(range=[0, 1.05])
    return fig


def draw_ga_comparison_bars(runs: dict) -> tuple[go.Figure, go.Figure]:
    """Return two bar charts comparing Best Fitness and Runtime across techniques."""
    labels = list(runs.keys())
    short_labels = [
        f"{SELECTION_METHODS.get(r['selection_method'], r['selection_method'])}\n"
        f"({CROSSOVER_METHODS.get(r['crossover_method'], r['crossover_method'])})"
        for r in runs.values()
    ]
    fitness_vals = [r["best_fitness"] for r in runs.values()]
    runtime_vals = [r["runtime_seconds"] for r in runs.values()]
    colors = [CHART_PALETTE[i % len(CHART_PALETTE)] for i in range(len(labels))]

    fig_fit = go.Figure(
        data=[
            go.Bar(
                x=short_labels,
                y=fitness_vals,
                marker_color=colors,
                text=[f"{v:.4f}" for v in fitness_vals],
                textposition="outside",
                hovertext=labels,
            )
        ]
    )
    _apply_dark_chart_layout(
        fig_fit,
        title="Best Fitness by Technique",
        x_title="Technique",
        y_title="Best Fitness",
        height=350,
    )
    fig_fit.update_yaxes(range=[0, 1.15])

    fig_time = go.Figure(
        data=[
            go.Bar(
                x=short_labels,
                y=runtime_vals,
                marker_color=colors,
                text=[f"{v:.3f}s" for v in runtime_vals],
                textposition="outside",
                hovertext=labels,
            )
        ]
    )
    _apply_dark_chart_layout(
        fig_time,
        title="Runtime (seconds) by Technique",
        x_title="Technique",
        y_title="Runtime (s)",
        height=350,
    )

    return fig_fit, fig_time


# =========================================================
# GA RESULTS & COMPARISON PANEL
# =========================================================

def render_ga_results_panel(puzzle, result, draw_board_fn, render_transparent_table_fn):
    """Render GA solution board, metrics, convergence plot, technique comparison, and tables."""
    init_ga_session_state()

    puzzle_key = st.session_state.puzzle_text.strip()
    if puzzle_key not in st.session_state.ga_comparison_runs or not st.session_state.ga_comparison_runs[puzzle_key]:
        _record_ga_run(st.session_state.puzzle_text, result)

    # Final Board
    final_figure = draw_board_fn(puzzle, result.solution)
    st.plotly_chart(
        final_figure,
        use_container_width=True,
        key="ga_final_solution_board",
    )

    graph = build_graph(puzzle)
    is_valid = validate_solution(graph, result.solution)
    meta = result.metadata or {}

    if result.success and is_valid:
        st.success(f"Solution found. {result.message}")
        st.success("Valid solution. All constraints are satisfied.")
    else:
        st.warning(result.message or "Stopped before finding an exact valid solution.")
        violations = meta.get("final_violations", {})
        if violations:
            st.caption(
                f"Remaining Violations — Degree Errors: {violations.get('degree_violations', 0)} | "
                f"Crossings: {violations.get('crossings', 0)} | "
                f"Components: {violations.get('components', 1)}"
            )

    # =========================================
    # PERFORMANCE METRICS
    # =========================================

    st.divider()
    st.markdown(
        """
        <div class="section-heading">
            Performance
        </div>

        <div class="section-description">
            Genetic Algorithm statistics and active configuration.
        </div>
        """,
        unsafe_allow_html=True,
    )

    sel_label = SELECTION_METHODS.get(
        meta.get("selection_method", st.session_state.ga_selection_method),
        st.session_state.ga_selection_method,
    )
    cross_label = CROSSOVER_METHODS.get(
        meta.get("crossover_method", st.session_state.ga_crossover_method),
        st.session_state.ga_crossover_method,
    )
    mutation_label = MUTATION_METHODS.get(
        meta.get("mutation_method", st.session_state.ga_mutation_method),
        st.session_state.ga_mutation_method,
    )
    elitism_val = meta.get("elitism_count", st.session_state.ga_elitism_count)

    st.caption(
        f"Selection: **{sel_label}**  •  Crossover: **{cross_label}**  •  "
        f"Mutation: **{mutation_label}**  •  Elitism: **{elitism_val}**"
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Runtime", f"{result.runtime_seconds:.4f} s")
    m2.metric("Best Fitness", f"{meta.get('best_fitness', 0.0):.4f}")
    m3.metric(
        "Generations",
        f"{meta.get('generations_run', 0)} / {meta.get('max_generations', st.session_state.ga_max_generations)}",
    )
    m4.metric("Evaluations", f"{result.nodes_explored:,}")

    if meta.get("best_fitness_history"):
        st.write("")
        st.plotly_chart(
            draw_ga_convergence_chart(result),
            use_container_width=True,
            key="ga_current_convergence_chart",
        )

    # =========================================
    # TECHNIQUE COMPARISON SECTION
    # =========================================

    st.divider()
    st.markdown(
        """
        <div class="section-heading">
            Compare Genetic Techniques
        </div>

        <div class="section-description">
            Run another technique on this puzzle or benchmark all selection methods side-by-side.
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        sel_keys = list(SELECTION_METHODS.keys())
        cross_keys = list(CROSSOVER_METHODS.keys())

        c1, c2 = st.columns(2)
        with c1:
            next_sel = st.selectbox(
                "Selection Technique",
                options=sel_keys,
                index=sel_keys.index(st.session_state.ga_selection_method),
                format_func=lambda k: SELECTION_METHODS[k],
                key="compare_ga_selection",
            )
        with c2:
            next_cross = st.selectbox(
                "Crossover Technique",
                options=cross_keys,
                index=cross_keys.index(st.session_state.ga_crossover_method),
                format_func=lambda k: CROSSOVER_METHODS[k],
                key="compare_ga_crossover",
            )

        mutation_keys = list(MUTATION_METHODS.keys())
        next_mutation = st.selectbox(
            "Mutation Technique",
            options=mutation_keys,
            index=mutation_keys.index(st.session_state.ga_mutation_method),
            format_func=lambda k: MUTATION_METHODS[k],
            key="compare_ga_mutation",
        )

        b1, b2, b3 = st.columns([1.2, 1.8, 0.9])

        with b1:
            if st.button("Run Selected Technique", use_container_width=True, key="btn_run_next_ga"):
                st.session_state.ga_selection_method = next_sel
                st.session_state.ga_crossover_method = next_cross
                st.session_state.ga_mutation_method = next_mutation
                st.session_state.solver_result = None
                st.session_state.solver_error = None
                st.rerun()

        with b2:
            if st.button(
                "Compare All Selection Methods (Roulette / Rank / Tournament)",
                use_container_width=True,
                key="btn_compare_all_selection",
            ):
                solver = GeneticAlgorithmSolver()
                with st.spinner("Running Roulette, Rank, and Tournament on this puzzle..."):
                    for method_key in ["roulette", "rank", "tournament"]:
                        cfg = _build_ga_config(
                            selection_method=method_key,
                            crossover_method=next_cross,
                            on_generation=None,
                            snapshot_interval=0,
                            record_snapshots=False,
                        )
                        comp_res = solver.solve(puzzle, config=cfg)
                        _record_ga_run(st.session_state.puzzle_text, comp_res)
                st.rerun()

        with b3:
            if st.button("Clear Chart", use_container_width=True, key="btn_clear_ga_runs"):
                st.session_state.ga_comparison_runs[puzzle_key] = {}
                _record_ga_run(st.session_state.puzzle_text, result)
                st.rerun()

    runs = st.session_state.ga_comparison_runs.get(puzzle_key, {})

    if runs:
        if len(runs) == 1:
            st.info(
                "Only 1 technique recorded so far. Select another technique above or click "
                "'Compare All Selection Methods' to compare curves side-by-side."
            )

        st.plotly_chart(
            draw_ga_comparison_convergence_chart(runs),
            use_container_width=True,
            key="ga_comparison_convergence_chart",
        )

        if len(runs) >= 2:
            fig_fit, fig_time = draw_ga_comparison_bars(runs)
            chart_col1, chart_col2 = st.columns(2)
            with chart_col1:
                st.plotly_chart(fig_fit, use_container_width=True, key="ga_comp_fit_bar")
            with chart_col2:
                st.plotly_chart(fig_time, use_container_width=True, key="ga_comp_time_bar")

        comparison_rows = []
        for run in runs.values():
            comparison_rows.append({
                "Selection": SELECTION_METHODS.get(run["selection_method"], run["selection_method"]),
                "Crossover": CROSSOVER_METHODS.get(run["crossover_method"], run["crossover_method"]),
                "Best Fitness": f"{run['best_fitness']:.4f}",
                "Generations": run["generations_run"],
                "Runtime (s)": f"{run['runtime_seconds']:.4f}",
                "Evaluations": f"{run['evaluations']:,}",
                "Status": "Correct" if run["success"] else "Mismatch",
            })

        render_transparent_table_fn(comparison_rows)

    # =========================================
    # ISLAND AND BRIDGE DETAILS (SAME AS BACKTRACKING)
    # =========================================

    st.divider()

    actual_degrees = calculate_island_degrees(graph, result.solution)
    island_data = [
        {
            "Island": island.id + 1,
            "Position": f"Row {island.row + 1}, Column {island.col + 1}",
            "Required": island.required_bridges,
            "Actual": actual_degrees[island.id],
            "Status": "Correct" if actual_degrees[island.id] == island.required_bridges else "Mismatch",
        }
        for island in puzzle.islands
    ]

    bridge_data = [
        {
            "Edge ID": edge.id,
            "Island A": edge.island_a + 1,
            "Island B": edge.island_b + 1,
            "Bridge Count": result.solution.get(edge.id, 0),
            "Type": "Double" if result.solution.get(edge.id, 0) == 2 else "Single",
        }
        for edge in graph.edges
        if result.solution.get(edge.id, 0) > 0
    ]

    if "details_view" not in st.session_state:
        st.session_state.details_view = None

    st.markdown(
        '<div class="section-heading">Solution Details</div>',
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "Island Details",
            key="ga_island_details_btn",
            use_container_width=True,
            type="primary" if st.session_state.details_view == "islands" else "secondary",
        ):
            st.session_state.details_view = (
                None if st.session_state.details_view == "islands" else "islands"
            )

    with col2:
        if st.button(
            "Bridge Details",
            key="ga_bridge_details_btn",
            use_container_width=True,
            type="primary" if st.session_state.details_view == "bridges" else "secondary",
        ):
            st.session_state.details_view = (
                None if st.session_state.details_view == "bridges" else "bridges"
            )

    if st.session_state.details_view == "islands":
        render_transparent_table_fn(island_data)
    elif st.session_state.details_view == "bridges":
        render_transparent_table_fn(bridge_data)
