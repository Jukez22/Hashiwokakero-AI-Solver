"""Fitness evaluation for candidate Hashi solutions."""

# TODO: Define penalty terms aligned with the shared validator.
"""Constraint violation evaluation and fitness calculation."""

from typing import Any

from src.core.graph import PuzzleGraph
from src.core.constraints import calculate_island_degrees
from src.core.connectivity import get_connected_islands
from src.genetic.chromosome import chromosome_to_assignments


def get_individual_fitness(individual: dict[str, Any]) -> float:
    """Named helper used for sorting individuals (replaces lambda)."""
    return individual["fitness"]


def count_connected_components(
    graph: PuzzleGraph,
    assignments: dict[int, int],
) -> int:
    """Count isolated island sub-networks (valid solution == 1)."""
    unvisited_islands: set[int] = set()
    for island in graph.puzzle.islands:
        unvisited_islands.add(island.id)

    components = 0
    while len(unvisited_islands) > 0:
        start_id = next(iter(unvisited_islands))
        reachable = get_connected_islands(
            graph,
            assignments,
            start_island_id=start_id,
        )
        unvisited_islands = unvisited_islands - reachable
        components += 1

    return components


def count_crossing_violations(
    graph: PuzzleGraph,
    assignments: dict[int, int],
) -> int:
    """Count active crossing bridge pairs using pre-computed crossing_pairs."""
    crossings = 0
    for edge_a, edge_b in graph.crossing_pairs:
        if assignments.get(edge_a, 0) > 0 and assignments.get(edge_b, 0) > 0:
            crossings += 1
    return crossings


def evaluate_constraints(
    graph: PuzzleGraph,
    chromosome: list[int],
) -> dict[str, Any]:
    """Return detailed constraint violations for GA fitness and MA local search."""
    assignments = chromosome_to_assignments(graph, chromosome)
    degrees = calculate_island_degrees(graph, assignments)

    degree_violations = 0
    for island in graph.puzzle.islands:
        actual = degrees[island.id]
        required = island.required_bridges
        degree_violations += abs(actual - required)

    crossings = count_crossing_violations(graph, assignments)
    components = count_connected_components(graph, assignments)
    disconnected_groups = max(0, components - 1)

    is_valid = (
        degree_violations == 0
        and crossings == 0
        and components == 1
    )

    return {
        "degree_violations": degree_violations,
        "crossings": crossings,
        "components": components,
        "disconnected_groups": disconnected_groups,
        "is_valid": is_valid,
    }


def evaluate_fitness(
    graph: PuzzleGraph,
    chromosome: list[int],
    w_degree: float = 2.0,
    w_cross: float = 10.0,
    w_conn: float = 5.0,
) -> tuple[float, dict[str, Any]]:
    """
    Compute normalized fitness in (0, 1].
    Fitness == 1.0 iff all Hashiwokakero constraints are satisfied.
    """
    details = evaluate_constraints(graph, chromosome)

    total_penalty = (
        w_degree * details["degree_violations"]
        + w_cross * details["crossings"]
        + w_conn * details["disconnected_groups"]
    )

    fitness = 1.0 / (1.0 + total_penalty)
    details["total_penalty"] = total_penalty
    return fitness, details