"""Genetic algorithm building blocks."""
"""Genetic Algorithm modular components."""

from src.genetic.chromosome import (
    create_random_chromosome,
    chromosome_to_assignments,
    assignments_to_chromosome,
)
from src.genetic.fitness import (
    get_individual_fitness,
    count_connected_components,
    count_crossing_violations,
    evaluate_constraints,
    evaluate_fitness,
)
from src.genetic.population import (
    initialize_population,
    get_population_stats,
)
from src.genetic.selection import (
    roulette_wheel_selection,
    rank_selection,
    tournament_selection,
    select_parent,
    select_survivors,
)
from src.genetic.crossover import (
    single_point_crossover,
    two_point_crossover,
    uniform_crossover,
    apply_crossover,
)
from src.genetic.mutation import (
    random_reset_mutation,
    step_mutation,
    apply_mutation,
)

__all__ = [
    "create_random_chromosome",
    "chromosome_to_assignments",
    "assignments_to_chromosome",
    "get_individual_fitness",
    "count_connected_components",
    "count_crossing_violations",
    "evaluate_constraints",
    "evaluate_fitness",
    "initialize_population",
    "get_population_stats",
    "roulette_wheel_selection",
    "rank_selection",
    "tournament_selection",
    "select_parent",
    "select_survivors",
    "single_point_crossover",
    "two_point_crossover",
    "uniform_crossover",
    "apply_crossover",
    "random_reset_mutation",
    "step_mutation",
    "apply_mutation",
]