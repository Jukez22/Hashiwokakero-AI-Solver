
"""Memetic Algorithm UI components and visualization."""

import time
import streamlit as st
import plotly.graph_objects as go
from dataclasses import replace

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

        "ma_selection_method": "rank",
        "ma_crossover_method": "single_point",
        "ma_mutation_method": "random_reset",
        "ma_survivor_method": "generational",

        "ma_crossover_rate": 0.85,
        "ma_mutation_rate": 0.08,
        "ma_tournament_size": 3,

        "ma_local_search_rate": 0.2,
        "ma_local_search_iterations": 50,

        "ma_elitism": 2,
        "ma_random_seed": 42,

        "ma_w_degree": 2.0,
        "ma_w_cross": 10.0,
        "ma_w_conn": 5.0,

        "ma_comparison_runs": {},
    }


    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def render_ma_landing_controls():
    """Render MA status badge and technique selectors on the landing page."""
    init_ma_session_state()

    st.markdown(
        """
        <div class="selection-note">
            <span class="status-pill">● AVAILABLE</span>
            &nbsp; Choose selection, crossover, mutation, and local search settings for the memetic algorithm.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")

    # Available techniques
    selection_methods = {
        "roulette": "Roulette Wheel",
        "tournament": "Tournament",
        "rank": "Rank Selection",
    }

    crossover_methods = {
        "single_point": "Single Point",
        "two_point": "Two Point",
    }

    mutation_methods = {
        "random_reset": "Random Reset",
        "step": "Step Mutation",
    }

    # Selection and Crossover
    col1, col2 = st.columns(2)

    with col1:
        selected_sel = st.selectbox(
            "Selection Technique",
            options=list(selection_methods.keys()),
            index=list(selection_methods.keys()).index(
                st.session_state.ma_selection_method
            ),
            format_func=lambda k: selection_methods[k],
            key="landing_ma_selection",
        )
        st.session_state.ma_selection_method = selected_sel

    with col2:
        selected_cross = st.selectbox(
            "Crossover Technique",
            options=list(crossover_methods.keys()),
            index=list(crossover_methods.keys()).index(
                st.session_state.ma_crossover_method
            ),
            format_func=lambda k: crossover_methods[k],
            key="landing_ma_crossover",
        )
        st.session_state.ma_crossover_method = selected_cross

    # Mutation and Elitism
    col3, col4 = st.columns(2)

    with col3:
        selected_mutation = st.selectbox(
            "Mutation Technique",
            options=list(mutation_methods.keys()),
            index=list(mutation_methods.keys()).index(
                st.session_state.ma_mutation_method
            ),
            format_func=lambda k: mutation_methods[k],
            key="landing_ma_mutation",
        )
        st.session_state.ma_mutation_method = selected_mutation

    with col4:
        max_elitism = max(
            0, int(st.session_state.ma_population_size) - 1
        )

        selected_elitism = st.number_input(
            "Elitism Count",
            min_value=0,
            max_value=max_elitism,
            value=min(int(st.session_state.ma_elitism), max_elitism),
            step=1,
            key="landing_ma_elitism",
        )
        st.session_state.ma_elitism = int(selected_elitism)

    # Tournament Size (only when Tournament is selected)
    if selected_sel == "tournament":
        t_col, _ = st.columns([1, 3])

        with t_col:
            t_size = st.number_input(
                "Tournament Size (k)",
                min_value=2,
                max_value=20,
                value=int(st.session_state.ma_tournament_size),
                step=1,
                key="landing_ma_tournament_size",
            )
            st.session_state.ma_tournament_size = int(t_size)

        # Local Search Settings
    st.write("")
    st.markdown("#### Local Search Settings")

    ls_col1, ls_col2 = st.columns(2)

    with ls_col1:
        local_search_rate = st.slider(
            "Local Search Rate",
            min_value=0.0,
            max_value=1.0,
            value=float(st.session_state.ma_local_search_rate),
            step=0.05,
            key="landing_ma_local_search_rate",
            help="Probability of applying Local Search to an offspring.",
        )
        st.session_state.ma_local_search_rate = local_search_rate

    with ls_col2:
        local_search_iterations = st.number_input(
            "Local Search Iterations",
            min_value=1,
            max_value=200,
            value=int(st.session_state.ma_local_search_iterations),
            step=5,
            key="landing_ma_local_search_iterations",
            help="Maximum number of Local Search improvement iterations.",
        )
        st.session_state.ma_local_search_iterations = int(
            local_search_iterations
        )

# =========================================================
# MA SIDEBAR SETTINGS
# =========================================================


def render_ma_sidebar_settings() -> float:
    """Render Memetic Algorithm settings and return animation speed."""

    init_ma_session_state()

    st.markdown("## Memetic Settings")
    st.caption("Genetic Evolution + Local Search")

    st.markdown("### Genetic Operators")

    selection_method = st.selectbox(
        "Selection Method",
        options=["rank", "roulette", "tournament"],
        index=["rank", "roulette", "tournament"].index(
            st.session_state.ma_selection_method
        ),
        format_func=lambda x: x.replace("_", " ").title(),
        key="sidebar_ma_selection",
    )

    crossover_method = st.selectbox(
        "Crossover Method",
        options=["single_point", "two_point"],
        index=["single_point", "two_point"].index(
            st.session_state.ma_crossover_method
        ),
        format_func=lambda x: x.replace("_", " ").title(),
        key="sidebar_ma_crossover",
    )

    mutation_method = st.selectbox(
        "Mutation Method",
        options=["random_reset", "step"],
        index=["random_reset", "step"].index(
            st.session_state.ma_mutation_method
        ),
        format_func=lambda x: x.replace("_", " ").title(),
        key="sidebar_ma_mutation",
    )

    survivor_method = st.selectbox(
        "Survivor Selection",
        options=["generational", "mu_plus_lambda"],
        index=["generational", "mu_plus_lambda"].index(
            st.session_state.ma_survivor_method
        ),
        format_func=lambda x: x.replace("_", " ").title(),
        key="sidebar_ma_survivor",
    )

    st.markdown("### Evolution Parameters")

    population_size = int(st.number_input(
        "Population Size",
        min_value=2,
        max_value=1000,
        value=int(st.session_state.ma_population_size),
        step=10,
        key="sidebar_ma_population",
    ))

    generations = int(st.number_input(
        "Max Generations",
        min_value=1,
        max_value=5000,
        value=int(st.session_state.ma_generations),
        step=10,
        key="sidebar_ma_generations",
    ))

    crossover_rate = float(st.slider(
        "Crossover Rate",
        min_value=0.0,
        max_value=1.0,
        value=float(st.session_state.ma_crossover_rate),
        step=0.05,
        key="sidebar_ma_crossover_rate",
    ))

    mutation_rate = float(st.slider(
        "Mutation Rate",
        min_value=0.0,
        max_value=1.0,
        value=float(st.session_state.ma_mutation_rate),
        step=0.01,
        key="sidebar_ma_mutation_rate",
    ))

    tournament_size = int(st.number_input(
        "Tournament Size",
        min_value=1,
        max_value=20,
        value=int(st.session_state.ma_tournament_size),
        step=1,
        key="sidebar_ma_tournament_size",
    ))

    elitism = int(st.number_input(
        "Elitism Count",
        min_value=0,
        max_value=population_size - 1,
        value=min(
            int(st.session_state.ma_elitism),
            population_size - 1,
        ),
        step=1,
        key="sidebar_ma_elitism",
    ))

    st.markdown("### Fitness Weights")

    w_degree = float(st.number_input(
        "Degree Weight",
        min_value=0.0,
        max_value=100.0,
        value=float(st.session_state.ma_w_degree),
        step=0.5,
        key="sidebar_ma_w_degree",
    ))

    w_cross = float(st.number_input(
        "Crossing Weight",
        min_value=0.0,
        max_value=100.0,
        value=float(st.session_state.ma_w_cross),
        step=0.5,
        key="sidebar_ma_w_cross",
    ))

    w_conn = float(st.number_input(
        "Connectivity Weight",
        min_value=0.0,
        max_value=100.0,
        value=float(st.session_state.ma_w_conn),
        step=0.5,
        key="sidebar_ma_w_conn",
    ))

    st.markdown("### Local Search")

    local_search_rate = float(st.slider(
        "Local Search Rate",
        min_value=0.0,
        max_value=1.0,
        value=float(st.session_state.ma_local_search_rate),
        step=0.05,
        key="sidebar_ma_ls_rate",
        help="Probability of applying Local Search to each offspring.",
    ))

    local_search_iterations = int(st.number_input(
        "Local Search Iterations",
        min_value=0,
        max_value=500,
        value=int(st.session_state.ma_local_search_iterations),
        step=5,
        key="sidebar_ma_ls_iterations",
    ))

    random_seed = int(st.number_input(
        "Random Seed",
        min_value=0,
        max_value=999999,
        value=int(st.session_state.ma_random_seed),
        step=1,
        key="sidebar_ma_seed",
    ))

    animation_speed = float(st.slider(
        "Visualization Delay",
        min_value=0.0,
        max_value=1.0,
        value=0.03,
        step=0.01,
        key="ma_animation_speed",
    ))

    if st.button(
        "Apply & Re-run MA",
        use_container_width=True,
        key="sidebar_ma_rerun",
    ):
        st.session_state.ma_selection_method = selection_method
        st.session_state.ma_crossover_method = crossover_method
        st.session_state.ma_mutation_method = mutation_method
        st.session_state.ma_survivor_method = survivor_method

        st.session_state.ma_population_size = population_size
        st.session_state.ma_generations = generations
        st.session_state.ma_crossover_rate = crossover_rate
        st.session_state.ma_mutation_rate = mutation_rate
        st.session_state.ma_tournament_size = tournament_size
        st.session_state.ma_elitism = elitism

        st.session_state.ma_w_degree = w_degree
        st.session_state.ma_w_cross = w_cross
        st.session_state.ma_w_conn = w_conn

        st.session_state.ma_local_search_rate = local_search_rate
        st.session_state.ma_local_search_iterations = local_search_iterations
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

        selection_method=st.session_state.ma_selection_method,
        crossover_method=st.session_state.ma_crossover_method,
        mutation_method=st.session_state.ma_mutation_method,
        survivor_method=st.session_state.ma_survivor_method,

        crossover_rate=float(st.session_state.ma_crossover_rate),
        mutation_rate=float(st.session_state.ma_mutation_rate),
        tournament_size=int(st.session_state.ma_tournament_size),

        w_degree=float(st.session_state.ma_w_degree),
        w_cross=float(st.session_state.ma_w_cross),
        w_conn=float(st.session_state.ma_w_conn),

        local_search_rate=float(st.session_state.ma_local_search_rate),
        local_search_iterations=int(
            st.session_state.ma_local_search_iterations
        ),

        elitism=int(st.session_state.ma_elitism),
        random_seed=int(st.session_state.ma_random_seed),
    )

# =========================================================
# MA TECHNIQUE COMPARISON HELPERS
# =========================================================

def _make_ma_technique_label(config: MemeticConfig) -> str:
    """Create a readable label for an MA configuration."""
    return (
        f"{config.selection_method.title()} | "
        f"{config.crossover_method.replace('_', ' ').title()} | "
        f"{config.mutation_method.replace('_', ' ').title()} | "
        f"LS {config.local_search_rate:.0%}"
    )


def _record_ma_run(puzzle_text: str, result, config: MemeticConfig):
    """Store an MA run for comparison on the current puzzle."""
    puzzle_key = puzzle_text.strip()

    if puzzle_key not in st.session_state.ma_comparison_runs:
        st.session_state.ma_comparison_runs[puzzle_key] = {}

    metadata = result.metadata or {}
    label = _make_ma_technique_label(config)

    st.session_state.ma_comparison_runs[puzzle_key][label] = {
        "label": label,
        "selection_method": config.selection_method,
        "crossover_method": config.crossover_method,
        "mutation_method": config.mutation_method,
        "local_search_rate": config.local_search_rate,
        "success": result.success,
        "best_fitness": float(metadata.get("best_fitness", 0.0)),
        "generations_run": int(metadata.get("generations_run", 0)),
        "runtime_seconds": float(result.runtime_seconds),
        "evaluations": int(result.nodes_explored),
        "local_search_calls": int(metadata.get("local_search_calls", 0)),
        "best_fitness_history": list(
            metadata.get("best_fitness_history", [])
        ),
        "avg_fitness_history": list(
            metadata.get("avg_fitness_history", [])
        ),
    }


def _run_ma_comparison(puzzle, config: MemeticConfig):
    """Run one MA configuration without live animation."""
    solver = MemeticAlgorithmSolver(config=config)
    return solver.solve(puzzle)


def draw_ma_comparison_convergence_chart(runs: dict) -> go.Figure:
    """Compare best-fitness convergence across MA configurations."""
    fig = go.Figure()

    for index, (label, run) in enumerate(runs.items()):
        history = run.get("best_fitness_history", [])

        if not history:
            continue

        color = CHART_PALETTE[index % len(CHART_PALETTE)]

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
        title="MA Technique Comparison — Best Fitness",
        x_title="Generation",
        y_title="Best Fitness",
        height=400,
    )

    fig.update_yaxes(range=[0, 1.05])
    return fig


def draw_ma_comparison_bars(runs: dict) -> tuple[go.Figure, go.Figure]:
    """Compare best fitness and runtime across MA configurations."""
    labels = list(runs.keys())
    fitness_values = [run["best_fitness"] for run in runs.values()]
    runtime_values = [run["runtime_seconds"] for run in runs.values()]
    colors = [
        CHART_PALETTE[index % len(CHART_PALETTE)]
        for index in range(len(labels))
    ]

    fig_fitness = go.Figure(
        data=[
            go.Bar(
                x=labels,
                y=fitness_values,
                marker_color=colors,
                text=[f"{value:.4f}" for value in fitness_values],
                textposition="outside",
            )
        ]
    )

    _apply_dark_chart_layout(
        fig_fitness,
        title="Best Fitness by MA Configuration",
        x_title="Configuration",
        y_title="Best Fitness",
        height=350,
    )
    fig_fitness.update_yaxes(range=[0, 1.15])

    fig_runtime = go.Figure(
        data=[
            go.Bar(
                x=labels,
                y=runtime_values,
                marker_color=colors,
                text=[f"{value:.3f}s" for value in runtime_values],
                textposition="outside",
            )
        ]
    )

    _apply_dark_chart_layout(
        fig_runtime,
        title="Runtime by MA Configuration",
        x_title="Configuration",
        y_title="Runtime (seconds)",
        height=350,
    )

    return fig_fitness, fig_runtime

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
        _record_ma_run(
            st.session_state.puzzle_text,
            result,
            config,
        )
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

        # =========================================
    # MA TECHNIQUE COMPARISON
    # =========================================

    st.divider()
    st.markdown("## Compare Memetic Techniques")
    st.caption(
        "Compare different Memetic configurations on the same puzzle."
    )

    puzzle_key = st.session_state.puzzle_text.strip()

    if (
        puzzle_key not in st.session_state.ma_comparison_runs
        or not st.session_state.ma_comparison_runs[puzzle_key]
    ):
        _record_ma_run(
            st.session_state.puzzle_text,
            result,
            _build_ma_config(),
        )

    with st.container(border=True):
        st.markdown("### Run Another Configuration")

        selection_options = ["rank", "roulette", "tournament"]
        crossover_options = ["single_point", "two_point"]
        mutation_options = ["random_reset", "step"]

        c1, c2 = st.columns(2)

        with c1:
            compare_selection = st.selectbox(
                "Selection Method",
                options=selection_options,
                index=selection_options.index(
                    st.session_state.ma_selection_method
                ),
                key="compare_ma_selection",
            )

        with c2:
            compare_crossover = st.selectbox(
                "Crossover Method",
                options=crossover_options,
                index=crossover_options.index(
                    st.session_state.ma_crossover_method
                ),
                key="compare_ma_crossover",
            )

        c3, c4 = st.columns(2)

        with c3:
            compare_mutation = st.selectbox(
                "Mutation Method",
                options=mutation_options,
                index=mutation_options.index(
                    st.session_state.ma_mutation_method
                ),
                key="compare_ma_mutation",
            )

        with c4:
            compare_ls_rate = st.slider(
                "Local Search Rate",
                min_value=0.0,
                max_value=1.0,
                value=float(st.session_state.ma_local_search_rate),
                step=0.05,
                key="compare_ma_ls_rate",
            )

        b1, b2 = st.columns(2)

        with b1:
            if st.button(
                "Run Selected Configuration",
                use_container_width=True,
                key="btn_run_selected_ma",
            ):
                comparison_config = replace(
                    _build_ma_config(),
                    selection_method=compare_selection,
                    crossover_method=compare_crossover,
                    mutation_method=compare_mutation,
                    local_search_rate=compare_ls_rate,
                )

                try:
                    with st.spinner("Running selected MA configuration..."):
                        comparison_result = _run_ma_comparison(
                            puzzle,
                            comparison_config,
                        )

                    _record_ma_run(
                        st.session_state.puzzle_text,
                        comparison_result,
                        comparison_config,
                    )
                    st.success("Configuration run completed.")

                except Exception as error:
                    st.error(f"Comparison failed: {error}")

        with b2:
            if st.button(
                "Compare All Selection Methods",
                use_container_width=True,
                key="btn_compare_all_ma_selection",
            ):
                base_config = replace(
                    _build_ma_config(),
                    crossover_method=compare_crossover,
                    mutation_method=compare_mutation,
                    local_search_rate=compare_ls_rate,
                )

                try:
                    with st.spinner(
                        "Comparing Roulette, Rank, and Tournament..."
                    ):
                        for method in selection_options:
                            comparison_config = replace(
                                base_config,
                                selection_method=method,
                            )

                            comparison_result = _run_ma_comparison(
                                puzzle,
                                comparison_config,
                            )

                            _record_ma_run(
                                st.session_state.puzzle_text,
                                comparison_result,
                                comparison_config,
                            )

                    st.success("All selection methods were tested.")

                except Exception as error:
                    st.error(f"Comparison failed: {error}")

        if st.button(
            "Clear Comparison",
            use_container_width=True,
            key="btn_clear_ma_comparison",
        ):
            st.session_state.ma_comparison_runs[puzzle_key] = {}
            _record_ma_run(
                st.session_state.puzzle_text,
                result,
                _build_ma_config(),
            )
            st.rerun()

    # =========================================
    # COMPARISON CHARTS AND TABLE
    # =========================================

    runs = st.session_state.ma_comparison_runs.get(
        puzzle_key,
        {},
    )

    if runs:
        if len(runs) == 1:
            st.info(
                "Only one configuration recorded. Run another configuration "
                "or compare all selection methods to see the differences."
            )

        st.plotly_chart(
            draw_ma_comparison_convergence_chart(runs),
            use_container_width=True,
            key="ma_comparison_convergence_chart",
        )

        if len(runs) >= 2:
            fitness_chart, runtime_chart = draw_ma_comparison_bars(runs)

            chart_col1, chart_col2 = st.columns(2)

            with chart_col1:
                st.plotly_chart(
                    fitness_chart,
                    use_container_width=True,
                    key="ma_comparison_fitness_chart",
                )

            with chart_col2:
                st.plotly_chart(
                    runtime_chart,
                    use_container_width=True,
                    key="ma_comparison_runtime_chart",
                )

        comparison_rows = []

        for run in runs.values():
            comparison_rows.append({
                "Selection": run["selection_method"].title(),
                "Crossover": run["crossover_method"].replace(
                    "_", " "
                ).title(),
                "Mutation": run["mutation_method"].replace(
                    "_", " "
                ).title(),
                "LS Rate": f"{run['local_search_rate']:.0%}",
                "Best Fitness": f"{run['best_fitness']:.4f}",
                "Generations": run["generations_run"],
                "Runtime (s)": f"{run['runtime_seconds']:.4f}",
                "Evaluations": f"{run['evaluations']:,}",
                "LS Calls": run["local_search_calls"],
                "Status": "Correct" if run["success"] else "Mismatch",
            })

        render_transparent_table_fn(comparison_rows)

    # =========================================
    # SOLUTION DETAILS
    # =========================================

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
