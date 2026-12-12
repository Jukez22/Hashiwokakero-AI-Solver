
"""Hashiwokakero AI Solver - Modern Dark Interface."""

import time
import textwrap
import html
import streamlit as st
import plotly.graph_objects as go

from src.core.puzzle import Puzzle
from src.core.graph import build_graph
from src.algorithms.backtracking import BacktrackingSolver
from src.algorithms.memetic_algorithm import (
    MemeticAlgorithmSolver,
    MemeticConfig,
)
from src.core.constraints import calculate_island_degrees
from src.core.validator import validate_solution
from app.components.ga_ui import (
    init_ga_session_state,
    render_ga_landing_controls,
    render_ga_sidebar_settings,
    run_ga_solver_live,
    render_ga_results_panel,
)


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Hashiwokakero",
    page_icon="🧩",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# =========================================================
# MODERN DARK THEME
# =========================================================

st.markdown(
    """
    <style>
    :root {
        --bg: #0B1120;
        --surface: #111B2D;
        --surface-hover: #17263B;
        --border: #263750;
        --text: #F3F6FC;
        --muted: #91A2BA;
        --accent: #67B7F7;
        --accent-strong: #3189D2;
    }

    .stApp {
        background:
            radial-gradient(
                ellipse at 50% -15%,
                rgba(49,137,210,.17),
                transparent 45%
            ),
            var(--bg);
        color: var(--text);
    }

    .block-container {
        max-width: 1120px;
        padding-top: 2rem;
        padding-bottom: 3.5rem;
    }

    h1, h2, h3, h4 {
        color: var(--text) !important;
    }

    p, label, .stMarkdown {
        color: #C3CDDC;
    }

    [data-testid="stSidebar"] {
        background: #101A2B;
        border-right: 1px solid var(--border);
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(17,27,45,.88);
        border: 1px solid var(--border);
        border-radius: 16px;
    }

    /* =========================================
       LANDING PAGE HERO
    ========================================= */

    .hero-wrapper {
        text-align: center;
        padding-top: 28px;
        padding-bottom: 35px;
    }

    .hero-icon {
        font-size: 48px;
        line-height: 1.3;
        margin-bottom: 15px;
    }

    .hero-title {
        color: #FFFFFF;
        font-size: clamp(38px, 5.5vw, 58px);
        font-weight: 850;
        letter-spacing: 2px;
        line-height: 1.1;
        margin: 0;
        text-align: center;
    }

    .hero-title span {
        color: #67B7F7;
    }

    .hero-subtitle {
        color: #A3B2C7;
        font-size: 15px;
        line-height: 1.8;
        margin-top: 15px;
        text-align: center;
    }

    .hero-divider {
        width: 65px;
        height: 3px;
        border-radius: 10px;
        background: #4A9BD5;
        margin: 25px auto 0 auto;
    }

    /* =========================================
       SECTION HEADINGS
    ========================================= */

    .section-heading {
        color: #F3F6FC;
        font-size: 19px;
        font-weight: 750;
        letter-spacing: -.3px;
        margin-top: 15px;
        margin-bottom: 5px;
    }

    .section-description {
        color: #91A2BA;
        font-size: 13px;
        margin-bottom: 18px;
    }

    /* =========================================
       RADIO OPTION CARDS
    ========================================= */

    div[data-testid="stRadio"] div[role="radiogroup"] {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        width: 100%;
    }

    div[data-testid="stRadio"] label[data-baseweb="radio"] {
        flex: 1 1 0;
        min-width: 130px;
        min-height: 105px;
        padding: 17px 13px;
        margin: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        text-align: center;
        border: 1px solid #2A3B55;
        border-radius: 14px;
        background: #111B2D;
        transition: all .2s ease;
    }

    div[data-testid="stRadio"] label[data-baseweb="radio"]:hover {
        border-color: #528CBF;
        background: #17263B;
        transform: translateY(-2px);
    }

    div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
        border-color: #4A9BD5;
        background: linear-gradient(
            145deg,
            rgba(49,137,210,.24),
            rgba(17,27,45,.98)
        );
        box-shadow: inset 0 0 0 1px rgba(103,183,247,.15);
    }

    div[data-testid="stRadio"] label[data-baseweb="radio"] p {
        color: #E5EDF8;
        font-size: 14px;
        font-weight: 700;
        margin: 0;
        text-align: center;
    }

    div[data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child {
        margin-right: 8px;
    }

    /* =========================================
       BUTTONS
    ========================================= */

    .stButton > button {
        background: linear-gradient(135deg, #3189D2, #286EAE);
        color: #FFFFFF;
        border: 1px solid #3D96DE;
        border-radius: 11px;
        min-height: 49px;
        font-weight: 750;
        letter-spacing: .4px;
        box-shadow: 0 8px 22px rgba(30,111,180,.18);
        transition: all .2s ease;
    }

    .stButton > button:hover {
        background: linear-gradient(135deg, #439DE5, #317DBE);
        border-color: #69B7F3;
        color: #FFFFFF;
        transform: translateY(-2px);
    }

    .stButton > button:disabled {
        background: #25364D;
        color: #7F91A9;
        border-color: #2A3B55;
        box-shadow: none;
    }

    /* =========================================
       INPUTS
    ========================================= */

    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div,
    .stTextArea textarea {
        background: #0E1727;
        color: var(--text);
        border-color: #2A3B55;
        border-radius: 10px;
    }

    .stTextArea textarea:focus {
        border-color: var(--accent-strong);
        box-shadow: 0 0 0 1px var(--accent-strong);
    }

    /* =========================================
       METRICS
    ========================================= */

    [data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--border);
        padding: 15px;
        border-radius: 12px;
    }

    [data-testid="stMetricLabel"] {
        color: var(--muted);
    }

    [data-testid="stMetricValue"] {
        color: var(--text);
    }

    /* =========================================
       TABLES AND EXPANDERS
    ========================================= */

    [data-testid="stDataFrame"] {
        border: 1px solid var(--border);
        border-radius: 12px;
        overflow: hidden;
    }

    [data-testid="stExpander"] {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 12px;
    }

    [data-testid="stAlert"] {
        border-radius: 11px;
    }

    .stCodeBlock {
        border-radius: 10px;
    }

    hr {
        border-color: var(--border);
    }

    #MainMenu, footer {
        visibility: hidden;
    }

    /* =========================================
       MOBILE
    ========================================= */

    @media(max-width:700px) {
        .block-container {
            padding-top: 1rem;
        }

        .hero-wrapper {
            padding-top: 15px;
        }

        .hero-title {
            font-size: 34px;
        }

        div[data-testid="stRadio"] label[data-baseweb="radio"] {
            flex-basis: 100%;
            min-height: 75px;
        }
    }


    /* Transparent Details Tables */

    [data-testid="stDataFrame"] {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }

    [data-testid="stDataFrame"] iframe {
        background: transparent !important;
    }

    [data-testid="stDataFrame"] > div {
        background: transparent !important;
        border: none !important;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# CONSTANTS AND SESSION STATE
# =========================================================

PUZZLE_EXAMPLES = {
    "Easy": """1 3
1 - 1""",

    "Medium": """1 5
1 - 2 - 1""",

    "Hard": """7 9
2 - 3 - 3 - 3 - 2
- - - - - - - - -
3 - 4 - 4 - 4 - 3
- - - - - - - - -
3 - 4 - 4 - 4 - 3
- - - - - - - - -
2 - 3 - 3 - 3 - 2""",
}


if "page" not in st.session_state:
    st.session_state.page = "landing"

if "solver_result" not in st.session_state:
    st.session_state.solver_result = None

if "solver_error" not in st.session_state:
    st.session_state.solver_error = None

if "puzzle_text" not in st.session_state:
    st.session_state.puzzle_text = PUZZLE_EXAMPLES["Easy"]

if "selected_algorithm" not in st.session_state:
    st.session_state.selected_algorithm = "Backtracking"

if "difficulty" not in st.session_state:
    st.session_state.difficulty = "Easy"

init_ga_session_state()

# =========================================================
# PUZZLE RENDERER
# =========================================================

def draw_board(puzzle, solution):

    graph = build_graph(puzzle)
    figure = go.Figure()

    # Grid
    for row in range(puzzle.rows):

        figure.add_shape(
            type="line",
            x0=-0.5,
            y0=row,
            x1=puzzle.cols - 0.5,
            y1=row,
            line=dict(color="#354252", width=1),
            layer="below",
        )

    for col in range(puzzle.cols):

        figure.add_shape(
            type="line",
            x0=col,
            y0=-0.5,
            x1=col,
            y1=puzzle.rows - 0.5,
            line=dict(color="#354252", width=1),
            layer="below",
        )

    island_lookup = {
        island.id: island
        for island in puzzle.islands
    }

    # Bridges
    for edge in graph.edges:

        bridge_count = solution.get(edge.id, 0)

        if bridge_count == 0:
            continue

        first = island_lookup[edge.island_a]
        second = island_lookup[edge.island_b]

        x1, y1 = first.col, first.row
        x2, y2 = second.col, second.row

        offsets = [0] if bridge_count == 1 else [-0.08, 0.08]

        for offset in offsets:

            if edge.horizontal:

                figure.add_trace(
                    go.Scatter(
                        x=[x1, x2],
                        y=[y1 + offset, y2 + offset],
                        mode="lines",
                        line=dict(color="#4A9BD5", width=4),
                        hoverinfo="skip",
                        showlegend=False,
                    )
                )

            else:

                figure.add_trace(
                    go.Scatter(
                        x=[x1 + offset, x2 + offset],
                        y=[y1, y2],
                        mode="lines",
                        line=dict(color="#4A9BD5", width=4),
                        hoverinfo="skip",
                        showlegend=False,
                    )
                )

    # Islands
    figure.add_trace(
        go.Scatter(
            x=[island.col for island in puzzle.islands],
            y=[island.row for island in puzzle.islands],
            mode="markers+text",
            text=[
                str(island.required_bridges)
                for island in puzzle.islands
            ],
            textposition="middle center",
            marker=dict(
                size=38,
                color="#D6A84B",
                line=dict(
                    color="#F0D18B",
                    width=1.5
                ),
            ),
            textfont=dict(
                size=16,
                color="#18212B",
                family="Arial"
            ),
            hovertemplate="Island: %{text}<extra></extra>",
            showlegend=False,
        )
    )

    figure.update_layout(
        height=max(430, puzzle.rows * 90),
        margin=dict(l=35, r=35, t=25, b=25),
        plot_bgcolor="#111B2D",
        paper_bgcolor="#111B2D",
        font=dict(color="#E5EAF0"),
        xaxis=dict(
            visible=False,
            range=[-0.5, puzzle.cols - 0.5],
            scaleanchor="y",
            scaleratio=1,
            fixedrange=True,
        ),
        yaxis=dict(
            visible=False,
            range=[puzzle.rows - 0.5, -0.5],
            fixedrange=True,
        ),
        showlegend=False,
    )

    return figure


# =========================================================
# LANDING PAGE
# =========================================================

def render_landing_page():

    # =========================================
    # MAIN PROJECT TITLE
    # =========================================

    hero_html = (
        '<div class="hero-wrapper">'
        '<div class="hero-icon">🧩</div>'
        '<h1 class="hero-title">HASHIWOKAKERO '
        '<span>SOLVER</span></h1>'

        '<div class="hero-divider"></div>'
        '</div>'
    )

    st.markdown(
        hero_html,
        unsafe_allow_html=True
    )
    # =========================================
    # ALGORITHM SELECTION
    # =========================================

    st.markdown(
        """
        <div class="section-heading">
            Choose Your Algorithm
        </div>

        <div class="section-description">
            Select the search strategy you want to use.
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(border=True):

        algorithm = st.radio(
            "Algorithm",
            [
                "Backtracking",
                "Genetic Algorithm",
                "Memetic Algorithm",
            ],
            horizontal=True,
            key="landing_algorithm",
            label_visibility="collapsed",
        )

        if "Backtracking" in algorithm:

            st.markdown(
                """
                <div class="selection-note">
                    <span class="status-pill">● AVAILABLE</span>
                    &nbsp; Constraint-based search with live visualization.
                </div>
                """,
                unsafe_allow_html=True,
            )

        elif "Genetic Algorithm" in algorithm:

            render_ga_landing_controls()

        elif "Memetic Algorithm" in algorithm:

            st.markdown(
                """
                <div class="selection-note">
                    <span class="status-pill">● AVAILABLE</span>
                    &nbsp; Genetic search enhanced with Local Search.
                </div>
                """,
                unsafe_allow_html=True,
            )

        else:

            st.caption(
                "This algorithm is displayed as a project option, "
                "but its implementation is not connected yet."
            )

    st.write("")
    st.write("")

    # =========================================
    # DIFFICULTY SELECTION
    # =========================================

    st.markdown(
        """
        <div class="section-heading">
            Choose Puzzle Difficulty
        </div>

        <div class="section-description">
            Start with a preset puzzle or create your own.
        </div>
        """,
        unsafe_allow_html=True,
    )

    difficulty_options = [
        "Easy",
        "Medium",
        "Hard",
        "Custom",
    ]

    with st.container(border=True):

        difficulty_choice = st.radio(
            "Difficulty",
            difficulty_options,
            horizontal=True,
            key="landing_difficulty",
            label_visibility="collapsed",
        )

        if "Easy" in difficulty_choice:
            difficulty = "Easy"

        elif "Medium" in difficulty_choice:
            difficulty = "Medium"

        elif "Hard" in difficulty_choice:
            difficulty = "Hard"

        else:
            difficulty = "Custom"

        # Custom puzzle
        if difficulty == "Custom":

            st.write("")

            puzzle_text = st.text_area(
                "Your Custom Puzzle",
                value=st.session_state.get(
                    "custom_puzzle_text",
                    "5 5\n1 - 2 - 1\n- - - - -\n2 - 4 - 2\n- - - - -\n1 - 2 - 1",
                ),
                height=180,
                key="custom_puzzle_text",
                help=(
                    "First line: rows and columns. "
                    "Then enter the grid using island numbers and hyphens."
                ),
                placeholder=(
                    "5 5\n"
                    "1 - 2 - 1\n"
                    "- - - - -\n"
                    "..."
                ),
            )

        else:

            puzzle_text = PUZZLE_EXAMPLES[difficulty]

            descriptions = {
                "Easy": "A small puzzle to get started.",
                "Medium": "A balanced challenge with more decisions.",
                "Hard": "A larger puzzle that requires deeper search.",
            }

            st.markdown(
                f"""
                <div class="selection-note">
                    {descriptions[difficulty]}
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.expander("Preview Puzzle"):

                st.code(
                    puzzle_text,
                    language="text"
                )



    # =========================================
    # START SOLVING BUTTON
    # =========================================

    st.write("")
    st.write("")

    col1, col2, col3 = st.columns([1, 1.5, 1])

    with col2:

        start_clicked = st.button(
            "START SOLVING  →",
            type="primary",
            use_container_width=True,
            disabled=(
                algorithm
                not in [
                    "Backtracking",
                    "Genetic Algorithm",
                    "Memetic Algorithm",
                ]
            ),
        )

    if start_clicked:

        st.session_state.selected_algorithm = algorithm
        st.session_state.difficulty = difficulty
        st.session_state.puzzle_text = puzzle_text

        st.session_state.solver_result = None
        st.session_state.solver_error = None

        st.session_state.page = "solver"

        st.rerun()


# =========================================================
# SOLVER PAGE
# =========================================================


def render_transparent_table(data):

    if not data:
        st.info("No data available.")
        return

    columns = list(data[0].keys())

    table_html = """
    <style>
        .transparent-table-wrapper {
            width: 100%;
            overflow-x: auto;
            margin-top: 15px;
        }

        table.transparent-table {
            width: 100%;
            border-collapse: collapse;
            background: transparent !important;
            color: #E5EDF8;
            font-size: 14px;
        }

        .transparent-table th {
            background: rgba(103, 183, 247, 0.10) !important;
            color: #67B7F7 !important;
            text-align: left;
            padding: 15px 18px;
            border-bottom: 1px solid rgba(145, 162, 186, 0.25);
            font-weight: 700;
            white-space: nowrap;
        }

        .transparent-table td {
            background: transparent !important;
            color: #D5DEEA !important;
            padding: 14px 18px;
            border-bottom: 1px solid rgba(145, 162, 186, 0.12);
            white-space: nowrap;
        }

        .transparent-table tr:hover td {
            background: rgba(103, 183, 247, 0.07) !important;
        }

        .transparent-table tr:last-child td {
            border-bottom: none;
        }
    </style>

    <div class="transparent-table-wrapper">
    <table class="transparent-table">
        <thead>
            <tr>
    """

    for column in columns:
        table_html += f"<th>{html.escape(str(column))}</th>"

    table_html += "</tr></thead><tbody>"

    for row in data:

        table_html += "<tr>"

        for column in columns:

            value = html.escape(str(row.get(column, "")))

            if column == "Status":
                if value == "Correct":
                    value = '<span style="color:#54D69A;font-weight:700;">Correct</span>'
                elif value == "Mismatch":
                    value = '<span style="color:#F08080;font-weight:700;">Mismatch</span>'

            table_html += f"<td>{value}</td>"

        table_html += "</tr>"

    table_html += """
        </tbody>
    </table>
    </div>
    """

    st.markdown(table_html, unsafe_allow_html=True)

def render_solver_page():

    solver_hero = (
        '<div class="hero-wrapper">'
        '<h1 class="hero-title" style="font-size:38px;">'
        'PUZZLE SOLVER'
        '</h1>'

        '</div>'
    )

    st.markdown(
        solver_hero,
        unsafe_allow_html=True
    )

    # =========================================
    # ADVANCED SETTINGS
    # =========================================

    with st.sidebar:

        if st.session_state.selected_algorithm == "Genetic Algorithm":
            animation_speed = render_ga_sidebar_settings()
        else:
            st.markdown("## Solver Settings")
            st.caption("Advanced configuration")

            max_nodes = st.number_input(
                "Maximum Search Nodes",
                min_value=1,
                value=100000,
                step=10000,
                key="solver_max_nodes",
            )

            animation_speed = st.slider(
                "Visualization Delay",
                min_value=0.0,
                max_value=1.0,
                value=0.05,
                step=0.01,
                key="solver_animation_speed",
            )

            st.divider()

            st.caption(
                f"Algorithm: {st.session_state.selected_algorithm}"
            )

            st.caption(
                f"Difficulty: {st.session_state.difficulty}"
            )





    # =========================================
    # LOAD PUZZLE
    # =========================================

    try:

        puzzle = Puzzle.from_problem(
            st.session_state.puzzle_text
        )

    except Exception as error:

        st.error(f"Invalid puzzle: {error}")

        if st.button("Return to Setup"):

            st.session_state.page = "landing"

            st.rerun()

        return

    st.markdown(
        """
        <div class="section-heading">
            Live Search Visualization
        </div>

        <div class="section-description">
            Watch the algorithm explore possible bridge connections.
        </div>
        """,
        unsafe_allow_html=True,
    )

    # =========================================
    # RUN SOLVER
    # =========================================

    if (
        st.session_state.solver_result is None
        and st.session_state.solver_error is None
    ):
        if st.session_state.selected_algorithm == "Genetic Algorithm":
            run_ga_solver_live(puzzle, draw_board, animation_speed)
            return

        live_status = st.empty()
        live_board = st.empty()
        progress_area = st.empty()

        initial_figure = draw_board(
            puzzle,
            {}
        )

        live_board.plotly_chart(
            initial_figure,
            use_container_width=True,
            key="initial_search_board",
        )

        live_step_counter = {"count": 0}

        # Progress callback

        def update_progress(stats):

            with progress_area.container():

                st.caption("SEARCH PROGRESS")

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Nodes Explored",
                    f"{stats['nodes_explored']:,}",
                )

                col2.metric(
                    "Backtracks",
                    f"{stats['backtracks']:,}",
                )

                col3.metric(
                    "Constraint Checks",
                    f"{stats['constraint_checks']:,}",
                )

                st.caption(
                    f"Elapsed time: {stats['elapsed']:.2f} seconds"
                )

        # Search visualization callback

        def update_search_state(state):

            live_step_counter["count"] += 1

            live_status.info(
                f"{state['event']}  |  "
                f"Nodes: {state['nodes_explored']:,}  |  "
                f"Backtracks: {state['backtracks']:,}"
            )

            current_figure = draw_board(
                puzzle,
                state["assignments"],
            )

            live_board.plotly_chart(
                current_figure,
                use_container_width=True,
                key=f"live_search_{live_step_counter['count']}",
            )

            time.sleep(animation_speed)

        
        def update_generation(step_data):

            live_step_counter["count"] += 1

            generation = step_data["generation"]
            best_fitness = step_data["fitness"]
            avg_fitness = step_data["avg_fitness"]
            elapsed = step_data["elapsed_seconds"]

            live_status.info(
                f"Generation: {generation}  |  "
                f"Best Fitness: {best_fitness:.4f}  |  "
                f"Average Fitness: {avg_fitness:.4f}"
            )

            with progress_area.container():

                st.caption("MEMETIC ALGORITHM PROGRESS")

                col1, col2, col3 = st.columns(3)

                col1.metric("Generation", generation)
                col2.metric("Best Fitness", f"{best_fitness:.4f}")
                col3.metric("Average Fitness", f"{avg_fitness:.4f}")

                st.caption(f"Elapsed time: {elapsed:.2f} seconds")

            current_figure = draw_board(
                puzzle,
                step_data["assignments"],
            )

            live_board.plotly_chart(
                current_figure,
                use_container_width=True,
                key=f"live_generation_{live_step_counter['count']}",
            )

            time.sleep(animation_speed)


        # Execute Backtracking

        try:

            result = None

            with st.spinner("Searching for a solution..."):

                
                selected_algorithm = st.session_state.selected_algorithm

                if selected_algorithm == "Backtracking":

                    solver = BacktrackingSolver()

                    result = solver.solve(
                        puzzle,
                        config={
                            "max_nodes": int(max_nodes),
                            "progress_interval": 100,
                            "progress_callback": update_progress,
                            "state_callback": update_search_state,
                        },
                    )

                elif selected_algorithm == "Memetic Algorithm":

                    memetic_config = MemeticConfig(
                        population_size=100,
                        generations=200,
                        local_search_rate=0.2,
                        local_search_iterations=50,
                        elitism=2,
                        random_seed=42,
                    )

                    solver = MemeticAlgorithmSolver(config=memetic_config)

                    result = solver.solve(
                        puzzle,
                        config={
                            "on_generation": update_generation,
                            "snapshot_interval": 1,
                        },
                    )
                    
                else:
                    raise ValueError(
                        f"Unsupported algorithm: {selected_algorithm}"
                    )

                st.session_state.solver_result = result


        except Exception as error:

            st.session_state.solver_error = str(error)

        st.rerun()

    # =========================================
    # HANDLE ERRORS
    # =========================================

    if st.session_state.solver_error is not None:

        st.error(
            f"An error occurred while solving: "
            f"{st.session_state.solver_error}"
        )

        if st.button(
            "Back to Setup",
            key="error_back"
        ):

            st.session_state.page = "landing"
            st.session_state.solver_error = None

            st.rerun()

        return

    result = st.session_state.solver_result

    # =========================================
    # FINAL SOLUTION
    # =========================================

    if st.session_state.selected_algorithm == "Genetic Algorithm":
        render_ga_results_panel(
            puzzle,
            result,
            draw_board,
            render_transparent_table,
        )
    elif result.success:

        final_figure = draw_board(
            puzzle,
            result.solution
        )

        st.plotly_chart(
            final_figure,
            use_container_width=True,
            key="final_solution_board",
        )

        graph = build_graph(puzzle)

        is_valid = validate_solution(
            graph,
            result.solution
        )

        if is_valid:
            st.success("Solution found and validated successfully.")
        else:
            st.error("A solution was generated, but validation failed.")

        # Validation



        st.markdown(
            """

            """,
            unsafe_allow_html=True,
        )

    
        # =========================================
        # PERFORMANCE
        # =========================================

        st.divider()

        st.markdown(
            """
            <div class="section-heading">
                Performance
            </div>

            <div class="section-description">
                Search statistics and execution information.
            </div>
            """,
            unsafe_allow_html=True,
        )

        metric1, metric2, metric3, metric4 = st.columns(4)

        metric1.metric(
            "Runtime",
            f"{result.runtime_seconds:.4f} s",
        )

        if st.session_state.selected_algorithm == "Backtracking":

            metric2.metric(
                "Nodes Explored",
                f"{result.nodes_explored:,}",
            )

            metric3.metric(
                "Backtracks",
                f"{result.backtracks:,}",
            )

            metric4.metric(
                "Constraint Checks",
                f"{result.constraint_checks:,}",
            )

        else:

            metric2.metric(
                "Generations",
                result.metadata.get("generations_run", 0),
            )

            metric3.metric(
                "Best Fitness",
                f"{result.metadata.get('best_fitness', 0):.4f}",
            )

            metric4.metric(
                "Local Search Calls",
                result.metadata.get("local_search_calls", 0),
            )
            st.metric(
                "Local Search Rate",
                f"{result.metadata.get('local_search_rate', 0):.0%}",
            )



        # =========================================
        # ISLAND AND BRIDGE DETAILS
        # =========================================

        # Build Island Data
        actual_degrees = calculate_island_degrees(
            graph,
            result.solution,
        )

        island_data = []

        for island in puzzle.islands:

            actual = actual_degrees[island.id]
            required = island.required_bridges

            island_data.append({
                "Island": island.id + 1,
                "Position": (
                    f"Row {island.row + 1}, "
                    f"Column {island.col + 1}"
                ),
                "Required": required,
                "Actual": actual,
                "Status": (
                    "Correct"
                    if actual == required
                    else "Mismatch"
                ),
            })

        # Build Bridge Data
        bridge_data = []

        for edge in graph.edges:

            count = result.solution.get(edge.id, 0)

            if count > 0:

                bridge_data.append({
                    "Edge ID": edge.id,
                    "Island A": edge.island_a + 1,
                    "Island B": edge.island_b + 1,
                    "Bridge Count": count,
                    "Type": (
                        "Double"
                        if count == 2
                        else "Single"
                    ),
                })


        # Details Selection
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
                key="island_details_btn",
                use_container_width=True,
                type="primary" if st.session_state.details_view == "islands" else "secondary",
            ):
                st.session_state.details_view = (
                    None if st.session_state.details_view == "islands"
                    else "islands"
                )

        with col2:
            if st.button(
                "Bridge Details",
                key="bridge_details_btn",
                use_container_width=True,
                type="primary" if st.session_state.details_view == "bridges" else "secondary",
            ):
                st.session_state.details_view = (
                    None if st.session_state.details_view == "bridges"
                    else "bridges"
                )

        # Display selected table only
        if st.session_state.details_view == "islands":

            render_transparent_table(island_data)

        elif st.session_state.details_view == "bridges":

            render_transparent_table(bridge_data)

    else:
        st.warning(
            result.message or "No valid solution was found for this puzzle."
    )

    # =========================================
    # SOLVE ANOTHER PUZZLE
    # =========================================

    st.write("")

    if st.button(
        "Solve Another Puzzle",
        type="primary"
    ):

        st.session_state.page = "landing"
        st.session_state.solver_result = None
        st.session_state.solver_error = None

        st.rerun()


# =========================================================
# APPLICATION ROUTER
# =========================================================

if st.session_state.page == "landing":

    render_landing_page()

else:

    render_solver_page()
