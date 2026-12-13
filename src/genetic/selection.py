"""Parent selection strategies."""

# TODO: Implement selection strategies and document their parameters.
"""Parent selection and survivor selection (elitism) strategies."""

import random
from typing import Any

from src.genetic.fitness import get_individual_fitness


def roulette_wheel_selection(
    population: list[dict[str, Any]],
    rng: random.Random,
) -> list[int]:
    """Fitness-proportionate (Roulette Wheel) parent selection."""
    total_fitness = 0.0
    for individual in population:
        total_fitness += individual["fitness"]

    if total_fitness <= 0.0:
        chosen = rng.choice(population)
        return chosen["chromosome"][:]

    pick = rng.uniform(0.0, total_fitness)
    running_sum = 0.0

    for individual in population:
        running_sum += individual["fitness"]
        if running_sum >= pick:
            return individual["chromosome"][:]

    return population[-1]["chromosome"][:]


def rank_selection(
    population: list[dict[str, Any]],
    rng: random.Random,
) -> list[int]:
    """Linear Rank Selection for steady selection pressure."""
    sorted_pop = sorted(population, key=get_individual_fitness)
    n = len(sorted_pop)
    total_rank = n * (n + 1) / 2.0 #calculate the total rank sum for the population, which is used to determine the selection probabilities for each individual based on their rank. The formula n * (n + 1) / 2 computes the sum of the first n natural numbers, where n is the number of individuals in the population. This total rank is used to normalize the selection probabilities, ensuring that individuals with higher ranks have a greater chance of being selected as parents for the next generation.

    pick = rng.uniform(0.0, total_rank)
    running_sum = 0.0

    for index in range(n):
        rank = index + 1
        running_sum += rank
        if running_sum >= pick:
            return sorted_pop[index]["chromosome"][:]

    return sorted_pop[-1]["chromosome"][:]


def tournament_selection(
    population: list[dict[str, Any]],
    rng: random.Random,
    tournament_size: int = 3,
) -> list[int]:
    """Tournament Selection: pick k random individuals and return the fittest."""
    k = min(tournament_size, len(population))
    contestants = rng.sample(population, k) #chooses k random individuals from the population without replacement, where k is the tournament size. The rng.sample function is used to randomly select k unique individuals from the population list, ensuring that each individual has an equal chance of being chosen for the tournament. This selection process creates a subset of contestants that will compete against each other based on their fitness scores to determine the fittest individual among them.
    best = contestants[0]

    for candidate in contestants[1:]:
        if candidate["fitness"] > best["fitness"]:
            best = candidate

    return best["chromosome"][:]


def select_parent(
    population: list[dict[str, Any]],
    method: str,
    rng: random.Random,
    tournament_size: int = 3,
) -> list[int]:
    """Dispatcher for parent selection methods."""
    if method == "roulette":
        return roulette_wheel_selection(population, rng)
    if method == "tournament":
        return tournament_selection(population, rng, tournament_size)
    if method == "rank":
        return rank_selection(population, rng)
    raise ValueError(
        f"Unsupported selection_method '{method}'. "
        "Choose from: 'rank', 'roulette', 'tournament'."
    )


def select_survivors(
    current_population: list[dict[str, Any]],
    offspring_population: list[dict[str, Any]],
    population_size: int,
    elitism_count: int,
    method: str = "generational",
) -> list[dict[str, Any]]:
    """
    Form the next generation using:
    - 'generational': Keep top `elitism_count` parents + fill rest with offspring.
    - 'mu_plus_lambda': Merge parents + offspring and keep best N overall.
    """
    sorted_parents = sorted(
        current_population,
        key=get_individual_fitness,
        reverse=True,
    )

    if method == "mu_plus_lambda":
        combined = sorted_parents + offspring_population
        combined.sort(key=get_individual_fitness, reverse=True)
        return combined[:population_size]

    if method == "generational":
        next_gen: list[dict[str, Any]] = []
        safe_elitism = min(elitism_count, population_size, len(sorted_parents))

        for index in range(safe_elitism):
            elite = sorted_parents[index]
            next_gen.append(
                {
                    "chromosome": elite["chromosome"][:],
                    "fitness": elite["fitness"],
                    "violations": dict(elite["violations"]),
                }
            )

        needed = population_size - len(next_gen)
        for index in range(min(needed, len(offspring_population))):
            next_gen.append(offspring_population[index])

        return next_gen

    raise ValueError(
        f"Unsupported survivor_method '{method}'. "
        "Choose from: 'generational', 'mu_plus_lambda'."
    )