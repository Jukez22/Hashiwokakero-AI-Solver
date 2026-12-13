"""Population initialization and management."""

# TODO: Implement population creation and replacement policies.
"""Population initialization and generation statistics."""

import random
from typing import Any

from src.core.graph import PuzzleGraph
from src.genetic.chromosome import create_random_chromosome
from src.genetic.fitness import evaluate_fitness, get_individual_fitness


def initialize_population(
    graph: PuzzleGraph,
    population_size: int,
    rng: random.Random,
    w_degree: float = 2.0,
    w_cross: float = 10.0,
    w_conn: float = 5.0,
) -> list[dict[str, Any]]:
    """
    Create initial population as a list of dicts:
    {"chromosome": list[int], "fitness": float, "violations": dict}
    """
    population: list[dict[str, Any]] = [] #list of dictionaries, where each dictionary represents an individual in the population. Each individual contains a chromosome (list of integers), its fitness score (float), and a dictionary of constraint violations (dict).
    for _ in range(population_size):
        chrom = create_random_chromosome(graph, rng)
        fit, details = evaluate_fitness(
            graph, chrom, w_degree, w_cross, w_conn
        )
        population.append(
            {
                "chromosome": chrom,
                "fitness": fit,
                "violations": details,
            }
        )
    return population


def get_population_stats(population: list[dict[str, Any]]) -> dict[str, Any]:
    """Return best individual and average fitness for the current generation."""
    sorted_pop = sorted(
        population,
        key=get_individual_fitness,
        reverse=True,
    )
    best_individual = sorted_pop[0]

    total_fitness = 0.0
    for individual in population:
        total_fitness += individual["fitness"]
    avg_fitness = total_fitness / len(population)

    return {
        "best": best_individual,
        "avg_fitness": avg_fitness,
    }