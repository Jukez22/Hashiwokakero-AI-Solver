
"""Island-based backtracking solver for Hashiwokakero."""

from time import perf_counter
from typing import Any

from src.algorithms.base_solver import BaseSolver, SolverResult
from src.core.puzzle import Puzzle
from src.core.graph import build_graph
from src.core.constraints import (
    is_partial_assignment_valid,
    calculate_island_degrees,
)
from src.core.connectivity import is_potentially_connected
from src.core.validator import validate_solution


class BacktrackingSolver(BaseSolver):
    """Solve Hashiwokakero using island-based DFS and constraint propagation."""

    def solve(
        self,
        puzzle: Puzzle,
        config: dict[str, Any] | None = None,
    ) -> SolverResult:

        start_time = perf_counter()
        config = config or {}

        nodes_explored = 0
        backtracks = 0
        constraint_checks = 0
        forced_assignments = 0
        connectivity_checks = 0
        connectivity_prunes = 0
        stopped_by_limit = False

        max_nodes = config.get("max_nodes")
        value_order = config.get("value_order", [2, 1, 0])
        progress_interval = config.get("progress_interval", 0)
        state_callback = config.get("state_callback")
        progress_callback = config.get("progress_callback")

        profiling = {
            "propagation_calls": 0,
            "propagation_seconds": 0.0,
            "enumeration_calls": 0,
            "enumeration_seconds": 0.0,
            "selection_calls": 0,
            "selection_seconds": 0.0,
            "connectivity_calls": 0,
            "connectivity_seconds": 0.0,
            "partial_validation_calls": 0,
            "partial_validation_seconds": 0.0,
        }

        if (
            not isinstance(value_order, (list, tuple))
            or len(value_order) != 3
            or any(type(value) is not int for value in value_order)
            or sorted(value_order) != [0, 1, 2]
        ):
            raise ValueError(
                "value_order must contain 0, 1, and 2 exactly once."
            )

        if max_nodes is not None and (
            type(max_nodes) is not int or max_nodes <= 0
        ):
            raise ValueError(
                "max_nodes must be a positive integer or None."
            )

        if (
            type(progress_interval) is not int
            or progress_interval < 0
        ):
            raise ValueError(
                "progress_interval must be a non-negative integer."
            )

        graph = build_graph(puzzle)

        assignments: dict[int, int] = {}
        solution: dict[int, int] | None = None

        island_lookup = {
            island.id: island
            for island in puzzle.islands
        }

        def profiled_partial_assignment_valid() -> bool:
            """Validate the current partial assignment and record its cost."""

            profile_start = perf_counter()
            profiling["partial_validation_calls"] += 1

            try:
                return is_partial_assignment_valid(
                    graph,
                    assignments,
                )
            finally:
                profiling["partial_validation_seconds"] += (
                    perf_counter() - profile_start
                )

        def profiled_connectivity_check() -> bool:
            """Check potential connectivity and record its cost."""

            profile_start = perf_counter()
            profiling["connectivity_calls"] += 1

            try:
                return is_potentially_connected(
                    graph,
                    assignments,
                )
            finally:
                profiling["connectivity_seconds"] += (
                    perf_counter() - profile_start
                )

        def emit_state(event):
            if state_callback is not None:
                state_callback({
                    "assignments": assignments.copy(),
                    "event": event,
                    "nodes_explored": nodes_explored,
                    "backtracks": backtracks,
                })


        def undo_assignments(edge_ids: list[int]) -> None:
            """Remove assignments and notify the UI."""

            changed = False

            for edge_id in reversed(edge_ids):
                if edge_id in assignments:
                    assignments.pop(edge_id)
                    changed = True

            if changed:
                emit_state("Backtracking: removing previous assignments")

        def propagate_forced_assignments() -> tuple[bool, list[int]]:
            """
            Repeatedly apply degree and crossing implications.

            Returns validity and the edge IDs added during this call.
            """

            nonlocal constraint_checks
            nonlocal forced_assignments

            added_edges: list[int] = []

            while True:
                degrees = calculate_island_degrees(graph, assignments)
                forced_values: dict[int, int] = {}

                # Degree-based propagation.
                for island in puzzle.islands:
                    remaining_edges = [
                        edge
                        for edge in graph.get_edges_for_island(island.id)
                        if edge.id not in assignments
                    ]

                    remaining_demand = (
                        island.required_bridges - degrees[island.id]
                    )

                    remaining_capacity = 2 * len(remaining_edges)

                    if (
                        remaining_demand < 0
                        or remaining_demand > remaining_capacity
                    ):
                        return False, added_edges

                    if not remaining_edges:
                        if remaining_demand != 0:
                            return False, added_edges
                        continue

                    if remaining_demand == 0:
                        for edge in remaining_edges:
                            previous = forced_values.get(edge.id)

                            if previous is not None and previous != 0:
                                return False, added_edges

                            forced_values[edge.id] = 0

                    elif remaining_demand == remaining_capacity:
                        for edge in remaining_edges:
                            previous = forced_values.get(edge.id)

                            if previous is not None and previous != 2:
                                return False, added_edges

                            forced_values[edge.id] = 2

                # Crossing-based propagation.
                positive_edge_ids = {
                    edge_id
                    for edge_id, count in assignments.items()
                    if count > 0
                }

                positive_edge_ids.update(
                    edge_id
                    for edge_id, count in forced_values.items()
                    if count > 0
                )

                for edge_id in positive_edge_ids:
                    for crossing_id in graph.get_crossing_edges(edge_id):

                        if crossing_id in assignments:
                            if assignments[crossing_id] > 0:
                                return False, added_edges
                            continue

                        previous = forced_values.get(crossing_id)

                        if previous is not None and previous != 0:
                            return False, added_edges

                        forced_values[crossing_id] = 0

                if not forced_values:
                    break

                for edge_id, bridge_count in forced_values.items():
                    if edge_id in assignments:
                        continue

                    assignments[edge_id] = bridge_count
                    added_edges.append(edge_id)
                    forced_assignments += 1

                    emit_state("Applying forced bridge assignment")
                constraint_checks += 1

                if not profiled_partial_assignment_valid():
                    return False, added_edges

            constraint_checks += 1

            if not profiled_partial_assignment_valid():
                return False, added_edges

            return True, added_edges

        def enumerate_island_options(
            island_id: int,
            degrees: dict[int, int],
            max_options: int | None = None,
            collect_options: bool = True,
        ) -> tuple[int, list[dict[int, int]]]:
            """
            Count feasible local assignments.

            Generate option dictionaries only when requested.
            """

            island = island_lookup[island_id]

            remaining_demand = (
                island.required_bridges - degrees[island_id]
            )

            remaining_edges = [
                edge
                for edge in graph.get_edges_for_island(island_id)
                if edge.id not in assignments
            ]

            remaining_edges.sort(
                key=lambda edge: (
                    -len(graph.get_crossing_edges(edge.id)),
                    edge.id,
                )
            )

            if (
                remaining_demand < 0
                or remaining_demand > 2 * len(remaining_edges)
            ):
                return 0, []

            existing_positive_edges = {
                edge_id
                for edge_id, count in assignments.items()
                if count > 0
            }

            options: list[dict[int, int]] = []
            current_option: dict[int, int] = {}
            selected_positive_edges: set[int] = set()

            option_count = 0
            stop_counting = False

            def enumerate_options(
                index: int,
                bridges_used: int,
            ) -> None:
                nonlocal option_count
                nonlocal stop_counting

                if stop_counting:
                    return

                if bridges_used > remaining_demand:
                    return

                edges_left = len(remaining_edges) - index

                if bridges_used + 2 * edges_left < remaining_demand:
                    return

                if index == len(remaining_edges):
                    if bridges_used == remaining_demand:
                        option_count += 1

                        if collect_options:
                            options.append(current_option.copy())

                        if (
                            max_options is not None
                            and option_count > max_options
                        ):
                            stop_counting = True

                    return

                edge = remaining_edges[index]

                for bridge_count in value_order:
                    if stop_counting:
                        return

                    next_total = bridges_used + bridge_count

                    if next_total > remaining_demand:
                        continue

                    if bridge_count > 0:
                        crossing_ids = graph.get_crossing_edges(edge.id)

                        if any(
                            crossing_id in existing_positive_edges
                            or crossing_id in selected_positive_edges
                            for crossing_id in crossing_ids
                        ):
                            continue

                    current_option[edge.id] = bridge_count

                    if bridge_count > 0:
                        selected_positive_edges.add(edge.id)

                    enumerate_options(index + 1, next_total)

                    if bridge_count > 0:
                        selected_positive_edges.remove(edge.id)

                    current_option.pop(edge.id, None)

            enumerate_options(0, 0)

            return option_count, options

        def profiled_enumerate_island_options(
            *args: Any,
            **kwargs: Any,
        ) -> tuple[int, list[dict[int, int]]]:
            """Measure the cost of enumerating one island's options."""

            profile_start = perf_counter()
            profiling["enumeration_calls"] += 1

            try:
                return enumerate_island_options(*args, **kwargs)
            finally:
                profiling["enumeration_seconds"] += (
                    perf_counter() - profile_start
                )

        def select_most_constrained_island(
        ) -> tuple[int | None, list[dict[int, int]]]:
            """Select the island with the fewest feasible assignments."""

            degrees = calculate_island_degrees(graph, assignments)

            best_island_id: int | None = None
            best_option_count: int | None = None
            best_score: tuple[float, ...] | None = None

            for island in puzzle.islands:
                remaining_edges = [
                    edge
                    for edge in graph.get_edges_for_island(island.id)
                    if edge.id not in assignments
                ]

                if not remaining_edges:
                    if degrees[island.id] != island.required_bridges:
                        return island.id, []
                    continue

                option_count, _ = profiled_enumerate_island_options(
                    island.id,
                    degrees,
                    max_options=best_option_count,
                    collect_options=False,
                )

                if option_count == 0:
                    return island.id, []

                if (
                    best_option_count is not None
                    and option_count > best_option_count
                ):
                    continue

                demand = (
                    island.required_bridges - degrees[island.id]
                )

                capacity = 2 * len(remaining_edges)

                tightness = (
                    demand / capacity
                    if capacity
                    else 0.0
                )

                score = (
                    option_count,
                    -tightness,
                    len(remaining_edges),
                    -island.required_bridges,
                    island.id,
                )

                if best_score is None or score < best_score:
                    best_score = score
                    best_island_id = island.id
                    best_option_count = option_count

            if best_island_id is None:
                return None, []

            _, best_options = profiled_enumerate_island_options(
                best_island_id,
                degrees,
                collect_options=True,
            )

            return best_island_id, best_options

        def search(check_connectivity: bool = False) -> bool:
            nonlocal nodes_explored
            nonlocal backtracks
            nonlocal constraint_checks
            nonlocal solution
            nonlocal stopped_by_limit
            nonlocal connectivity_checks
            nonlocal connectivity_prunes

            if max_nodes is not None and nodes_explored >= max_nodes:
                stopped_by_limit = True
                return False

            nodes_explored += 1

            # Progress logging.
            if (
                progress_interval > 0
                and nodes_explored % progress_interval == 0
            ):
                elapsed = perf_counter() - start_time

                nodes_per_second = (
                    nodes_explored / elapsed
                    if elapsed > 0
                    else 0
                )

                print(
                    f"[BACKTRACKING PROGRESS] "
                    f"Nodes: {nodes_explored:,} | "
                    f"Backtracks: {backtracks:,} | "
                    f"Connectivity Checks: {connectivity_checks:,} | "
                    f"Connectivity Prunes: {connectivity_prunes:,} | "
                    f"Elapsed: {elapsed:.2f}s | "
                    f"Speed: {nodes_per_second:.2f} nodes/sec",
                    flush=True,
                )

            profile_start = perf_counter()
            profiling["propagation_calls"] += 1

            try:
                propagation_valid, forced_edges = (
                    propagate_forced_assignments()
                )
            finally:
                profiling["propagation_seconds"] += (
                    perf_counter() - profile_start
                )

            if not propagation_valid:
                undo_assignments(forced_edges)
                backtracks += 1
                return False


            if (
                progress_callback is not None
                and progress_interval > 0
                and nodes_explored % progress_interval == 0
            ):
                progress_callback({
                    "nodes_explored": nodes_explored,
                    "backtracks": backtracks,
                    "constraint_checks": constraint_checks,
                    "connectivity_checks": connectivity_checks,
                    "elapsed": perf_counter() - start_time,
                    "speed": (
                        nodes_explored / (perf_counter() - start_time)
                        if perf_counter() - start_time > 0
                        else 0
                    ),})
            # Connectivity can only become more restricted when an edge
            # changes from undecided to zero.
            forced_zero = any(
                assignments[edge_id] == 0
                for edge_id in forced_edges
            )

            if check_connectivity or forced_zero:
                connectivity_checks += 1

                if not profiled_connectivity_check():
                    connectivity_prunes += 1
                    undo_assignments(forced_edges)
                    backtracks += 1
                    return False

            # Validate a complete assignment.
            if len(assignments) == len(graph.edges):
                constraint_checks += 1

                if validate_solution(graph, assignments):
                    solution = assignments.copy()
                    return True

                undo_assignments(forced_edges)
                backtracks += 1
                return False

            profile_start = perf_counter()
            profiling["selection_calls"] += 1

            try:
                island_id, options = select_most_constrained_island()
            finally:
                profiling["selection_seconds"] += (
                    perf_counter() - profile_start
                )

            if island_id is None or not options:
                undo_assignments(forced_edges)
                backtracks += 1
                return False

            # Branch on a complete local assignment.
            for option in options:
                branch_edges: list[int] = []

                for edge_id, bridge_count in option.items():
                    assignments[edge_id] = bridge_count
                    branch_edges.append(edge_id)

                    emit_state("Trying a new bridge assignment")
                constraint_checks += 1

                if profiled_partial_assignment_valid():
                    branch_has_zero = any(
                        bridge_count == 0
                        for bridge_count in option.values()
                    )

                    if search(check_connectivity=branch_has_zero):
                        return True

                undo_assignments(branch_edges)

                if stopped_by_limit:
                    undo_assignments(forced_edges)
                    return False

                backtracks += 1

            undo_assignments(forced_edges)
            return False

        constraint_checks += 1

        initial_state_valid = profiled_partial_assignment_valid()

        # Check initial connectivity once.
        success = (
            search(check_connectivity=True)
            if initial_state_valid
            else False
        )

        runtime_seconds = perf_counter() - start_time

        if success:
            message = "Solution found and validated."
        elif stopped_by_limit:
            message = "Search stopped because the node limit was reached."
        else:
            message = "No valid solution found."

        return SolverResult(
            success=success,
            solution=solution or {},
            runtime_seconds=runtime_seconds,
            nodes_explored=nodes_explored,
            backtracks=backtracks,
            constraint_checks=constraint_checks,
            message=message,
            metadata={
                "candidate_edges": len(graph.edges),
                "islands": len(puzzle.islands),
                "crossing_pairs": len(graph.crossing_pairs),
                "max_nodes": max_nodes,
                "value_order": list(value_order),
                "branch_strategy": "island_mrv",
                "propagation": True,
                "propagation_types": ["degree", "crossing"],
                "forced_assignments": forced_assignments,
                "mrv_optimization": "count_then_generate",
                "connectivity_pruning": True,
                "connectivity_strategy": "check_on_zero_assignment",
                "connectivity_checks": connectivity_checks,
                "connectivity_prunes": connectivity_prunes,
                "progress_interval": progress_interval,
                "profiling": profiling,
            },
        )
