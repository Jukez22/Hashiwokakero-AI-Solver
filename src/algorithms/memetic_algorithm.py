
"""Memetic Algorithm solver for Hashiwokakero.

The Memetic Algorithm combines a Genetic Algorithm with
a Local Search phase to improve selected individuals.
"""
import random
from math import ceil
from dataclasses import dataclass
from typing import Any

from src.algorithms.genetic_algorithm import GeneticAlgorithmSolver
from src.algorithms.base_solver import SolverResult
from src.core.puzzle import Puzzle

from src.genetic.chromosome import (
    chromosome_to_assignments,
    assignments_to_chromosome,
)

from src.memetic.local_search import local_search



@dataclass
class MemeticConfig:
    """Configuration parameters for the Memetic Algorithm."""

    # Genetic Algorithm settings
    population_size: int = 100
    generations: int = 200

    selection_method: str = "rank"
    crossover_method: str = "single_point"
    mutation_method: str = "random_reset"
    survivor_method: str = "generational"

    crossover_rate: float = 0.85
    mutation_rate: float = 0.08
    tournament_size: int = 3

    # Fitness weights
    w_degree: float = 2.0
    w_cross: float = 10.0
    w_conn: float = 5.0

    # Memetic-specific settings
    local_search_rate: float = 0.2
    local_search_iterations: int = 50

    elitism: int = 2
    random_seed: int | None = 42

    def validate(self) -> None:
        """Validate the configuration parameters."""

        if self.population_size < 2:
            raise ValueError("population_size must be at least 2.")

        if self.generations <= 0:
            raise ValueError("generations must be positive.")

        if self.selection_method not in {
            "rank", "roulette", "tournament"
        }:
            raise ValueError("Unsupported selection_method.")

        if self.crossover_method not in {
            "single_point", "two_point"
        }:
            raise ValueError("Unsupported crossover_method.")

        if self.mutation_method not in {
            "random_reset", "step"
        }:
            raise ValueError("Unsupported mutation_method.")

        if self.survivor_method not in {
            "generational", "mu_plus_lambda"
        }:
            raise ValueError("Unsupported survivor_method.")

        if not 0.0 <= self.crossover_rate <= 1.0:
            raise ValueError("crossover_rate must be between 0 and 1.")

        if not 0.0 <= self.mutation_rate <= 1.0:
            raise ValueError("mutation_rate must be between 0 and 1.")

        if self.tournament_size < 1:
            raise ValueError("tournament_size must be positive.")

        if not 0.0 <= self.local_search_rate <= 1.0:
            raise ValueError(
                "local_search_rate must be between 0 and 1."
            )

        if self.local_search_iterations < 0:
            raise ValueError(
                "local_search_iterations cannot be negative."
            )

        if not 0 <= self.elitism < self.population_size:
            raise ValueError(
                "elitism must be non-negative and smaller "
                "than population_size."
            )



class MemeticAlgorithmSolver:
    """Combine Genetic Algorithm evolution with Local Search."""

    def __init__(
        self,
        genetic_solver=None,
        local_search=None,
        config: MemeticConfig | None = None,
):
        self.genetic_solver = (
            genetic_solver if genetic_solver is not None
            else GeneticAlgorithmSolver()
    )

        self.local_search = local_search
        self.config = config or MemeticConfig()
        self.config.validate()

        self.random = random.Random(self.config.random_seed)
        self.best_solution = None
        self.best_fitness = None
        self.local_search_calls = 0

    
    def set_genetic_solver(self, genetic_solver):
        """Attach a Genetic Algorithm solver."""
        if genetic_solver is None:
            raise ValueError("Genetic solver cannot be None.")

        self.genetic_solver = genetic_solver

    def set_local_search(self, local_search):
        """Attach a Local Search component."""
        if local_search is None:
            raise ValueError("Local Search cannot be None.")

        self.local_search = local_search

    
    def _build_genetic_config(self):
        return {
            "population_size": self.config.population_size,
            "max_generations": self.config.generations,

            "selection_method": self.config.selection_method,
            "crossover_method": self.config.crossover_method,
            "mutation_method": self.config.mutation_method,
            "survivor_method": self.config.survivor_method,

            "crossover_rate": self.config.crossover_rate,
            "mutation_rate": self.config.mutation_rate,
            "tournament_size": self.config.tournament_size,

            "w_degree": self.config.w_degree,
            "w_cross": self.config.w_cross,
            "w_conn": self.config.w_conn,

            "elitism_count": self.config.elitism,

            "local_search_prob": self.config.local_search_rate,
            "local_search_func": self._local_search_callback,

            "seed": self.config.random_seed,
        }


    def _local_search_callback(self, chromosome, graph):
        """
        Apply Local Search to a GA chromosome.
        """

        self.local_search_calls += 1

        # Convert chromosome into bridge assignments
        assignments = chromosome_to_assignments(
            graph,
            chromosome,
        )

        # Improve the assignments using Local Search
        improved_assignments = local_search(
            graph=graph,
            assignments=assignments,
            max_iterations=self.config.local_search_iterations,
        )

        # Convert improved assignments back into chromosome
        improved_chromosome = assignments_to_chromosome(
            graph,
            improved_assignments,
        )

        return improved_chromosome

    
    def _select_individuals_for_local_search(self, population):
        """Select population indices for local search."""

        if not population:
            return []

        rate = self.config.local_search_rate

        if rate == 0:
            return []

        selected_count = max(
            1,
            int(len(population) * rate)
        )

        selected_count = min(selected_count, len(population))

        selected_indices = self.random.sample(
            range(len(population)),
            selected_count
        )

        return selected_indices

    
    def _apply_local_search(self, population, selected_indices, puzzle):
        """Improve selected individuals using Local Search."""

        if self.local_search is None:
            raise ValueError("Local Search is not configured.")

        improved_population = list(population)

        for index in selected_indices:
            original_solution = population[index]

            improved_solution = self.local_search.improve(
                solution=original_solution,
                puzzle=puzzle,
                max_iterations=self.config.local_search_iterations
            )

            if improved_solution is not None:
                improved_population[index] = improved_solution

        return improved_population


    def _preserve_best_solution(
        self,
        population,
        fitness_function,
        maximize=True
    ):
        """Preserve the best solution across generations."""

        if not population:
            return []

        preserved_population = list(population)

        # Find the best individual in the current population.
        best_index = max(
            range(len(population)),
            key=lambda i: fitness_function(population[i])
        ) if maximize else min(
            range(len(population)),
            key=lambda i: fitness_function(population[i])
        )

        current_best = population[best_index]
        current_fitness = fitness_function(current_best)

        # Initialize the global best.
        if self.best_solution is None:
            self.best_solution = current_best
            self.best_fitness = current_fitness

        else:
            # Update the global best if current generation is better.
            is_better = (
                current_fitness > self.best_fitness
                if maximize
                else current_fitness < self.best_fitness
            )

            if is_better:
                self.best_solution = current_best
                self.best_fitness = current_fitness

        # Preserve the global best inside the population.
        if self.best_solution not in preserved_population:
            worst_index = min(
                range(len(preserved_population)),
                key=lambda i: fitness_function(preserved_population[i])
            ) if maximize else max(
                range(len(preserved_population)),
                key=lambda i: fitness_function(preserved_population[i])
            )

            preserved_population[worst_index] = self.best_solution

        return preserved_population



    
    def solve(
        self,
        puzzle: Puzzle,
        config: dict[str, Any] | None = None,
    ) -> SolverResult:
        """
        Run the Memetic Algorithm using the Genetic Algorithm
        with an integrated Local Search callback.
        """

        # 1. Reset best solution tracking.
        self.best_solution = None
        self.best_fitness = None
        self.local_search_calls = 0

        # 2. Build the GA configuration.
        ga_config = self._build_genetic_config()

        # 3. Apply optional GA configuration overrides.
        if config is not None:
            ga_config.update(config)

        # 4. Ensure the Memetic settings are preserved.
        ga_config["local_search_prob"] = self.config.local_search_rate
        ga_config["local_search_func"] = self._local_search_callback

        # 5. Run the Genetic Algorithm with Local Search.
        result = self.genetic_solver.solve(
            puzzle=puzzle,
            config=ga_config,
        )

        # 6. Update the result metadata to identify the MA.
        result.metadata["algorithm"] = "MA"
        result.metadata["local_search_rate"] = (
            self.config.local_search_rate
        )
        result.metadata["local_search_iterations"] = (
            self.config.local_search_iterations
        )
        result.metadata["local_search_calls"] = self.local_search_calls

        return result



        
    
    



    def select_local_search_indices(
        self,
        ranked_indices: list[int],
        population_size: int,
    ) -> list[int]:
        """Select individuals for local search.

        ranked_indices must be ordered from best to worst.
        Elite individuals are excluded from modification.
        """

        if population_size <= 0:
            raise ValueError("population_size must be positive.")

        if len(ranked_indices) != population_size:
            raise ValueError(
                "ranked_indices must contain every population index."
            )

        if sorted(ranked_indices) != list(range(population_size)):
            raise ValueError(
                "ranked_indices must contain unique valid indices."
            )

        if self.config.local_search_rate == 0:
            return []

        # Number of individuals selected for local search.
        selected_count = ceil(
            population_size * self.config.local_search_rate
        )

        # Exclude elites to preserve the best original individuals.
        candidates = ranked_indices[self.config.elitism:]

        return candidates[:selected_count]
