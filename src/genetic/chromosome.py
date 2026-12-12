"""Chromosome representation for candidate bridge assignments."""

# TODO: Define encoding and decoding once the puzzle representation is finalized.
"""Chromosome encoding and conversion helpers for Hashiwokakero GA."""

import random

from src.core.graph import PuzzleGraph


def create_random_chromosome(
    graph: PuzzleGraph,
    rng: random.Random,
) -> list[int]:
    """Generate a random integer chromosome with genes in {0, 1, 2}."""
    chromosome: list[int] = []
    for _ in range(len(graph.edges)):
        chromosome.append(rng.randint(0, 2))
    return chromosome


def chromosome_to_assignments(
    graph: PuzzleGraph,
    chromosome: list[int],
) -> dict[int, int]:
    """Convert chromosome list into project assignments dict {edge.id: bridges}."""
    assignments: dict[int, int] = {}
    for index, edge in enumerate(graph.edges):
        assignments[edge.id] = int(chromosome[index])
    return assignments


def assignments_to_chromosome(
    graph: PuzzleGraph,
    assignments: dict[int, int],
) -> list[int]:
    """Convert assignments dict {edge.id: bridges} back to a chromosome list."""
    chromosome: list[int] = []
    for edge in graph.edges:
        bridge_count = int(assignments.get(edge.id, 0))
        chromosome.append(bridge_count)
    return chromosome