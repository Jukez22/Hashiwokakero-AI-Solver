
"""Memetic Algorithm UI components and visualization."""

import time
import streamlit as st
import plotly.graph_objects as go

from src.algorithms.memetic_algorithm import (
    MemeticAlgorithmSolver,
    MemeticConfig,
)
from src.core.graph import build_graph
from src.core.constraints import calculate_island_degrees
from src.core.validator import validate_solution


CHART_PALETTE = [
    "#67B7F7",
    "#54D69A",
    "#D6A84B",
    "#F08080",
    "#B794F4",
    "#F6AD55",
]


# =========================================================
# SESSION STATE
# =========================================================

def init_ma_session_state():
    """Initialize MA-specific session state."""
    defaults = {
        "ma_population_size": 100,
        "ma_generations": 200,
        "ma_local_search_rate": 0.2,
        "ma_local_search_iterations": 50,
        "ma_elitism": 2,
        "ma_random_seed": 42,
        "ma_comparison_runs": {},
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


# =========================================================
# MA SIDEBAR SETTINGS
# =========================================================

def render_ma_sidebar_settings() -> float:
    """Render Memetic Algorithm settings and return animation speed."""

    init_ma_session_state()

    st.markdown("## Memetic Settings")
    st.caption("Evolutionary search + Local Search")

    population_size = int(
        st.number_input(
            "Population Size",
            min_value=2,
            max_value=1000,
            value=int(st.session_state.ma_population_size),
            step=10,
            key="sidebar_ma_population",
        )
    )

    generations = int(
        st.number_input(
            "Max Generations",
            min_value=1,
            max_value=5000,
            value=int(st.session_state.ma_generations),
            step=10,
            key="sidebar_ma_generations",
        )
    )

    local_search_rate = float(
        st.slider(
            "Local Search Rate",
            min_value=0.0,
            max_value=1.0,
            value=float(st.session_state.ma_local_search_rate),
            step=0.05,
            key="sidebar_ma_ls_rate",
            help="Probability of applying Local Search to each offspring.",
        )
    )

    local_search_iterations = int(
        st.number_input(
            "Local Search Iterations",
            min_value=0,
            max_value=500,
            value=int(st.session_state.ma_local_search_iterations),
            step=5,
            key="sidebar_ma_ls_iterations",
        )
    )

    elitism = int(
        st.number_input(
            "Elitism Count",
            min_value=0,
            max_value=population_size - 1,
            value=min(
                int(st.session_state.ma_elitism),
                population_size - 1,
            ),
            step=1,
            key="sidebar_ma_elitism",
        )
    )

    random_seed = int(
        st.number_input(
            "Random Seed",
            min_value=0,
            max_value=999999,
            value=int(st.session_state.ma_random_seed),
            step=1,
            key="sidebar_ma_seed",
        )
    )

    animation_speed = float(
        st.slider(
            "Visualization Delay",
            min_value=0.0,
            max_value=1.0,
            value=0.03,
            step=0.01,
            key="ma_animation_speed",
        )
    )

    if st.button(
        "Apply & Re-run MA",
        use_container_width=True,
        key="sidebar_ma_rerun",
    ):
        st.session_state.ma_population_size = population_size
        st.session_state.ma_generations = generations
        st.session_state.ma_local_search_rate = local_search_rate
        st.session_state.ma_local_search_iterations = local_search_iterations
        st.session_state.ma_elitism = elitism
        st.session_state.ma_random_seed = random_seed

        st.session_state.solver_result = None
        st.session_state.solver_error = None
        st.rerun()

    st.divider()
    st.caption(f"Algorithm: {st.session_state.selected_algorithm}")
    st.caption(f"Difficulty: {st.session_state.difficulty}")

    return animation_speed


# =========================================================
# CONFIGURATION
# =========================================================

def _build_ma_config() -> MemeticConfig:
    """Build MemeticConfig from current UI settings."""

    return MemeticConfig(
        population_size=int(st.session_state.ma_population_size),
        generations=int(st.session_state.ma_generations),
        local_search_rate=float(st.session_state.ma_local_search_rate),
        local_search_iterations=int(
            st.session_state.ma_local_search_iterations
        ),
        elitism=int(st.session_state.ma_elitism),
        random_seed=int(st.session_state.ma_random_seed),
    )


# =========================================================
# LIVE MA EXECUTION
# =========================================================

def run_ma_solver_live(puzzle, draw_board_fn, animation_speed: float):
    """Execute MA with live generation updates."""

    init_ma_session_state()

    live_status = st.empty()
    live_board = st.empty()
    progress_area = st.empty()

    initial_figure = draw_board_fn(puzzle, {})
    live_board.plotly_chart(
        initial_figure,
        use_container_width=True,
        key="ma_initial_search_board",
    )

    live_step_counter = {"count": 0}
    max_generations = int(st.session_state.ma_generations)

    def on_generation_update(step_data):
        live_step_counter["count"] += 1

        generation = step_data["generation"]
        fitness = step_data["fitness"]
        avg_fitness = step_data["avg_fitness"]
        violations = step_data["violations"]
        elapsed = step_data["elapsed_seconds"]

        live_status.info(
            f"Generation {generation}/{max_generations} | "
            f"Best Fitness: {fitness:.4f} | "
            f"Local Search Rate: "
            f"{st.session_state.ma_local_search_rate:.0%}"
        )

        current_figure = draw_board_fn(
            puzzle,
            step_data["assignments"],
        )

        live_board.plotly_chart(
            current_figure,
            use_container_width=True,
            key=f"ma_live_search_{live_step_counter['count']}",
        )

        with progress_area.container():
            st.caption("MEMETIC EVOLUTION PROGRESS")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Generation",
                f"{generation} / {max_generations}",
            )
            col2.metric("Best Fitness", f"{fitness:.4f}")
            col3.metric(
                "Degree Errors",
                violations.get("degree_violations", 0),
            )
            col4.metric(
                "Crossings / Components",
                f"{violations.get('crossings', 0)} / "
                f"{violations.get('components', 1)}",
            )

            st.caption(
                f"Average Fitness: {avg_fitness:.4f} | "
                f"Elapsed Time: {elapsed:.2f} seconds"
            )

        if animation_speed > 0:
            time.sleep(animation_speed)

    try:
        config = _build_ma_config()
        solver = MemeticAlgorithmSolver(config=config)

        with st.spinner("Running Memetic Algorithm..."):
            result = solver.solve(
                puzzle,
                config={
                    "on_generation": on_generation_update,
                    "snapshot_interval": 1,
                    "record_snapshots": True,
                },
            )

        st.session_state.solver_result = result
        st.session_state.solver_error = None

    except Exception as error:
        st.session_state.solver_error = str(error)
        st.session_state.solver_result = None

    st.rerun()


# =========================================================
# CHART LAYOUT
# =========================================================

def _apply_dark_chart_layout(
    fig: go.Figure,
    title: str,
    x_title: str,
    y_title: str,
    height: int = 350,
):
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=15, color="#F3F6FC"),
        ),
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


# =========================================================
# FITNESS CHART
# =========================================================

def draw_ma_convergence_chart(result) -> go.Figure:
    """Draw Best and Average Fitness across generations."""

    metadata = result.metadata or {}

    best_history = metadata.get("best_fitness_history", [])
    avg_history = metadata.get("avg_fitness_history", [])

    generations = list(range(1, len(best_history) + 1))

    fig = go.Figure()

    if best_history:
        fig.add_trace(
            go.Scatter(
                x=generations,
                y=best_history,
                mode="lines",
                name="Best Fitness",
                line=dict(color="#67B7F7", width=2.8),
            )
        )

    if avg_history:
        fig.add_trace(
            go.Scatter(
                x=list(range(1, len(avg_history) + 1)),
                y=avg_history,
                mode="lines",
                name="Average Fitness",
                line=dict(
                    color="#D6A84B",
                    width=2,
                    dash="dash",
                ),
            )
        )

    _apply_dark_chart_layout(
        fig,
        title="Memetic Algorithm — Fitness Progression",
        x_title="Generation",
        y_title="Fitness",
        height=360,
    )

    fig.update_yaxes(range=[0, 1.05])

    return fig


# =========================================================
# MA RESULTS PANEL
# =========================================================

def render_ma_results_panel(
    puzzle,
    result,
    draw_board_fn,
    render_transparent_table_fn,
):
    """Render MA solution, performance, charts and solution details."""

    init_ma_session_state()

    metadata = result.metadata or {}

    # Final board
    final_figure = draw_board_fn(puzzle, result.solution)

    st.plotly_chart(
        final_figure,
        use_container_width=True,
        key="ma_final_solution_board",
    )

    graph = build_graph(puzzle)
    is_valid = validate_solution(graph, result.solution)

    # Solution status
    if result.success and is_valid:
        st.success("Valid solution found. All constraints are satisfied.")
    else:
        st.warning(
            result.message
            or "No exact valid solution was found."
        )

        violations = metadata.get("final_violations", {})

        if violations:
            st.caption(
                f"Remaining Violations — "
                f"Degree Errors: {violations.get('degree_violations', 0)} | "
                f"Crossings: {violations.get('crossings', 0)} | "
                f"Components: {violations.get('components', 1)}"
            )

    # Performance
    st.divider()
    st.markdown("## Memetic Algorithm Performance")
    st.caption("Genetic evolution combined with Local Search.")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Runtime",
        f"{result.runtime_seconds:.4f} s",
    )
    col2.metric(
        "Best Fitness",
        f"{metadata.get('best_fitness', 0.0):.4f}",
    )
    col3.metric(
        "Generations",
        f"{metadata.get('generations_run', 0)} / "
        f"{metadata.get('max_generations', st.session_state.ma_generations)}",
    )
    col4.metric(
        "Evaluations",
        f"{result.nodes_explored:,}",
    )

    # Local Search metrics
    st.markdown("### Local Search Statistics")

    ls_col1, ls_col2, ls_col3 = st.columns(3)

    ls_col1.metric(
        "Local Search Calls",
        f"{metadata.get('local_search_calls', 0):,}",
    )
    ls_col2.metric(
        "Local Search Rate",
        f"{metadata.get('local_search_rate', 0.0):.0%}",
    )
    ls_col3.metric(
        "Iterations per Call",
        metadata.get("local_search_iterations", 0),
    )

    # Fitness chart
    if metadata.get("best_fitness_history"):
        st.divider()
        st.plotly_chart(
            draw_ma_convergence_chart(result),
            use_container_width=True,
            key="ma_current_convergence_chart",
        )

    # Solution details
    st.divider()
    st.markdown("## Solution Details")

    actual_degrees = calculate_island_degrees(
        graph,
        result.solution,
    )

    island_data = [
        {
            "Island": island.id + 1,
            "Position": (
                f"Row {island.row + 1}, "
                f"Column {island.col + 1}"
            ),
            "Required": island.required_bridges,
            "Actual": actual_degrees[island.id],
            "Status": (
                "Correct"
                if actual_degrees[island.id] == island.required_bridges
                else "Mismatch"
            ),
        }
        for island in puzzle.islands
    ]

    bridge_data = [
        {
            "Edge ID": edge.id,
            "Island A": edge.island_a + 1,
            "Island B": edge.island_b + 1,
            "Bridge Count": result.solution.get(edge.id, 0),
            "Type": (
                "Double"
                if result.solution.get(edge.id, 0) == 2
                else "Single"
            ),
        }
        for edge in graph.edges
        if result.solution.get(edge.id, 0) > 0
    ]

    if "ma_details_view" not in st.session_state:
        st.session_state.ma_details_view = None

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "Island Details",
            key="ma_island_details_btn",
            use_container_width=True,
            type=(
                "primary"
                if st.session_state.ma_details_view == "islands"
                else "secondary"
            ),
        ):
            st.session_state.ma_details_view = (
                None
                if st.session_state.ma_details_view == "islands"
                else "islands"
            )

    with col2:
        if st.button(
            "Bridge Details",
            key="ma_bridge_details_btn",
            use_container_width=True,
            type=(
                "primary"
                if st.session_state.ma_details_view == "bridges"
                else "secondary"
            ),
        ):
            st.session_state.ma_details_view = (
                None
                if st.session_state.ma_details_view == "bridges"
                else "bridges"
            )

    if st.session_state.ma_details_view == "islands":
        render_transparent_table_fn(island_data)

    elif st.session_state.ma_details_view == "bridges":
        render_transparent_table_fn(bridge_data)
