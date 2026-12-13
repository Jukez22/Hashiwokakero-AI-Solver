"""Crossover operators for candidate chromosomes."""

# TODO: Implement and test crossover operators.
"""Crossover operators for Hashiwokakero GA."""

import random


def single_point_crossover(
    parent1: list[int],
    parent2: list[int],
    rng: random.Random,
) -> tuple[list[int], list[int]]:#tuple of two lists of integers representing the offspring chromosomes resulting from the crossover operation.
    """Split parents at one random cut point and exchange tails."""
    length = len(parent1)
    if length < 2:
        return parent1[:], parent2[:]#returns copies of the parent chromosomes as offspring without performing crossover, since there are not enough genes to perform a meaningful crossover operation.

    point = rng.randint(1, length - 1)
    child1 = parent1[:point] + parent2[point:]
    child2 = parent2[:point] + parent1[point:]
    return child1, child2


def two_point_crossover(
    parent1: list[int],
    parent2: list[int],
    rng: random.Random,
) -> tuple[list[int], list[int]]:
    """Swap the middle segment between two random cut points."""
    length = len(parent1)
    if length < 3:
        return single_point_crossover(parent1, parent2, rng)

    point1 = rng.randint(1, length - 2)
    point2 = rng.randint(point1 + 1, length - 1)

    child1 = parent1[:point1] + parent2[point1:point2] + parent1[point2:]
    child2 = parent2[:point1] + parent1[point1:point2] + parent2[point2:]
    return child1, child2




def apply_crossover(
    parent1: list[int],
    parent2: list[int],
    crossover_rate: float,
    method: str,
    rng: random.Random,
) -> tuple[list[int], list[int]]:
    """Apply the selected crossover operator with probability crossover_rate."""
    if rng.random() > crossover_rate:
        return parent1[:], parent2[:]

    if method == "single_point":
        return single_point_crossover(parent1, parent2, rng)
    if method == "two_point":
        return two_point_crossover(parent1, parent2, rng)

    raise ValueError(
        f"Unsupported crossover_method '{method}'. "
        "Choose from: 'uniform', 'single_point', 'two_point'."
    )