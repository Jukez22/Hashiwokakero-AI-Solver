"""Chromosome representation for candidate bridge assignments."""

# TODO: Define encoding and decoding once the puzzle representation is finalized.
"""Chromosome encoding and conversion helpers for Hashiwokakero GA."""

import random

from src.core.graph import PuzzleGraph


def create_random_chromosome(
    graph: PuzzleGraph, # Type Annotation: Specify the type of the graph parameter as PuzzleGraph.
    rng: random.Random,
) -> list[int]:#type Annotation: Specify the return type of the function as a list of integers.
    """Generate a random integer chromosome with genes in {0, 1, 2}."""
    chromosome: list[int] = []#type Annotation: Specify the type of the chromosome variable as a list of integers.
    for _ in range(len(graph.edges)):
        chromosome.append(rng.randint(0, 2))
    return chromosome

#function to convert a chromosome list into a dictionary of project assignments, where the keys are edge IDs and the values are the number of bridges assigned to each edge.
def chromosome_to_assignments(
    graph: PuzzleGraph,
    chromosome: list[int],
) -> dict[int, int]:
    """Convert chromosome list into project assignments dict {edge.id: bridges}."""
    assignments: dict[int, int] = {}
    for index, edge in enumerate(graph.edges):#enumerate over the edges of the graph, getting both the index and the edge object.
        assignments[edge.id] = int(chromosome[index])#enumerate returns a tuple containing the index and the corresponding edge object. The edge.id is used as the key in the assignments dictionary, and the value is obtained by converting the corresponding gene in the chromosome list to an integer.
    return assignments#int of the chromosome index is assigned to the corresponding edge ID in the assignments dictionary.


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