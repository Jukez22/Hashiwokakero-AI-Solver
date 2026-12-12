"""Mutation operators for candidate chromosomes."""

# TODO: Implement mutation operators that respect chromosome bounds.
"""Mutation operators for Hashiwokakero GA."""

import random


def random_reset_mutation(
    chromosome: list[int],
    mutation_rate: float,
    rng: random.Random,
) -> list[int]:
    """Randomly replace a mutated gene with a different value in {0, 1, 2}."""
    mutated = chromosome[:]
    all_values = [0, 1, 2]

    for index in range(len(mutated)):
        if rng.random() < mutation_rate:
            current = mutated[index]
            alternatives: list[int] = []
            for value in all_values:
                if value != current:
                    alternatives.append(value)
            mutated[index] = rng.choice(alternatives)

    return mutated


def step_mutation(
    chromosome: list[int],
    mutation_rate: float,
    rng: random.Random,
) -> list[int]:
    """Gently increment or decrement a bridge count by 1 within [0, 2]."""
    mutated = chromosome[:]

    for index in range(len(mutated)):
        if rng.random() < mutation_rate:
            current = mutated[index]
            if current == 0:
                mutated[index] = 1
            elif current == 2:
                mutated[index] = 1
            else:
                mutated[index] = rng.choice([0, 2])

    return mutated


def apply_mutation(
    chromosome: list[int],
    mutation_rate: float,
    method: str,
    rng: random.Random,
) -> list[int]:
    """Dispatcher for mutation strategies."""
    if method == "random_reset":
        return random_reset_mutation(chromosome, mutation_rate, rng)
    if method == "step":
        return step_mutation(chromosome, mutation_rate, rng)
    raise ValueError(
        f"Unsupported mutation_method '{method}'. "
        "Choose from: 'random_reset', 'step'."
    )