"""Fitness evaluation for candidate Hashi solutions."""

# TODO: Define penalty terms aligned with the shared validator.
"""Constraint violation evaluation and fitness calculation."""

from typing import Any

from src.core.graph import PuzzleGraph
from src.core.constraints import calculate_island_degrees
from src.core.connectivity import get_connected_islands
from src.genetic.chromosome import chromosome_to_assignments


def get_individual_fitness(individual: dict[str, Any]) -> float: #individual is a dictionary with string keys and values of any type, and the function returns a float representing the fitness of the individual.
    """Named helper used for sorting individuals (replaces lambda)."""
    return individual["fitness"]


def count_connected_components(
    graph: PuzzleGraph,
    assignments: dict[int, int],
) -> int:
    """Count isolated island sub-networks (valid solution == 1)."""
    unvisited_islands: set[int] = set() #create an empty set called unvisited_islands to keep track of the islands that have not been visited yet. The type annotation set[int] indicates that this set will contain integers, which represent the IDs of the islands in the puzzle graph.
    for island in graph.puzzle.islands:
        unvisited_islands.add(island.id)#add every island's id to the set

    components = 0
    while len(unvisited_islands) > 0:
        start_id = next(iter(unvisited_islands))
        reachable = get_connected_islands( #get all islands that are connected to the starting island
            graph,
            assignments,
            start_island_id=start_id,
        )
        unvisited_islands = unvisited_islands - reachable #remove the reachable islands from the unvisited_islands set. The expression unvisited_islands - reachable creates a new set that contains only the elements in unvisited_islands that are not in reachable. This effectively marks the islands that have been visited and are part of the current connected component, so they won't be considered in future iterations of the while loop.
        components += 1 #number of connected components is incremented by 1 for each iteration of the while loop, which corresponds to finding a new connected component in the graph. The loop continues until all islands have been visited and assigned to a connected component, at which point the function returns the total count of connected components found in the graph.

    return components


def count_crossing_violations( #num of pairs of crossing bridges in the current assignment
    graph: PuzzleGraph,
    assignments: dict[int, int],
) -> int:
    """Count active crossing bridge pairs using pre-computed crossing_pairs."""
    crossings = 0
    for edge_a, edge_b in graph.crossing_pairs: #graph.crossing_pairs is a list of tuples, where each tuple contains two edges that cross each other in the puzzle graph. The for loop iterates over each pair of crossing edges, unpacking the tuple into edge_a and edge_b variables for further processing.
        if assignments.get(edge_a, 0) > 0 and assignments.get(edge_b, 0) > 0:
            crossings += 1
    return crossings


def evaluate_constraints( #returns a dictionary containing the number of degree violations, crossing violations, connected components, disconnected groups, and a boolean indicating whether the solution is valid or not.
    graph: PuzzleGraph,
    chromosome: list[int],
) -> dict[str, Any]:
    """Return detailed constraint violations for GA fitness and MA local search."""
    assignments = chromosome_to_assignments(graph, chromosome)
    degrees = calculate_island_degrees(graph, assignments)

    degree_violations = 0
    for island in graph.puzzle.islands:
        actual = degrees[island.id] #number of bridges connected to the island in the current assignment, which is obtained from the degrees dictionary using the island's ID as the key.
        required = island.required_bridges #number of bridges that are required to be connected to the island in a valid solution, which is obtained from the island object itself.
        degree_violations += abs(actual - required) #number of degree violations is incremented by the absolute difference between the actual and required number of bridges for each island. This captures how far the current assignment deviates from the required bridge counts, contributing to the overall penalty for constraint violations in the fitness evaluation.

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
    w_degree: float = 2.0, #weight for degree violations in the fitness calculation. A higher value increases the penalty for not meeting the required number of bridges for each island.
    w_cross: float = 10.0, #weight for crossing violations in the fitness calculation. A higher value increases the penalty for having crossing bridges in the current assignment.
    w_conn: float = 5.0,   #weight for disconnected groups in the fitness calculation. A higher value increases the penalty for having multiple disconnected components in the current assignment, encouraging solutions that connect all islands into a single network.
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