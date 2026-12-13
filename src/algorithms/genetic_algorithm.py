"""Genetic Algorithm solver for Hashiwokakero."""

##\ TODO: Implement the GA loop using src.genetic components.
#"""Genetic Algorithm solver for Hashiwokakero."""

import random
from time import perf_counter
from typing import Any, Callable

from src.algorithms.base_solver import BaseSolver, SolverResult
from src.core.puzzle import Puzzle
from src.core.graph import PuzzleGraph, build_graph
from src.core.validator import validate_solution
from src.genetic.chromosome import chromosome_to_assignments
from src.genetic.fitness import evaluate_fitness
from src.genetic.population import initialize_population, get_population_stats
from src.genetic.selection import select_parent, select_survivors
from src.genetic.crossover import apply_crossover
from src.genetic.mutation import apply_mutation


class GeneticAlgorithmSolver(BaseSolver):
    """
    Solve Hashiwokakero using a configurable Genetic Algorithm.

    - Live GUI progress via `config["on_generation"]` and `metadata["snapshots"]`.
    - Ready for Memetic Algorithm via `apply_local_search()` or `config["local_search_func"]`.
    """

    def apply_local_search(
        self,
        chromosome: list[int],
        graph: PuzzleGraph,
        config: dict[str, Any],#Algorithm configuration dictionary containing parameters for the genetic algorithm, including the local search function to be applied to the chromosome.
    ) -> list[int]:
        """Hook for Memetic Algorithm (no-op in pure GA)."""
        local_search_func: Callable | None = config.get("local_search_func")
        if local_search_func is not None:
            return local_search_func(chromosome, graph)
        return chromosome

    def solve(
        self,
        puzzle: Puzzle,
        config: dict[str, Any] | None = None,#algorithm configuration dictionary containing parameters for the genetic algorithm, such as population size, mutation rate, crossover rate, selection method, and other relevant settings. If not provided, default values will be used.
    ) -> SolverResult:
        start_time = perf_counter()
        config = config or {}

        population_size = int(config.get("population_size", 100))
        max_generations = int(config.get("max_generations", 300))
        crossover_rate = float(config.get("crossover_rate", 0.85))
        mutation_rate = float(config.get("mutation_rate", 0.08))
        elitism_count = int(config.get("elitism_count", 2))
        tournament_size = int(config.get("tournament_size", 3))

        selection_method = str(config.get("selection_method", "rank"))
        crossover_method = str(config.get("crossover_method", "single_point"))##
        mutation_method = str(config.get("mutation_method", "random_reset"))
        survivor_method = str(config.get("survivor_method", "generational"))

        w_degree = float(config.get("w_degree", 2.0))
        w_cross = float(config.get("w_cross", 10.0))
        w_conn = float(config.get("w_conn", 5.0))

        local_search_prob = float(config.get("local_search_prob", 1.0))
        seed = config.get("seed")

        progress_interval = int(config.get("progress_interval", 0))
        snapshot_interval = int(config.get("snapshot_interval", 10))
        record_snapshots = bool(config.get("record_snapshots", True))
        on_generation: Callable | None = config.get("on_generation")

        if population_size < 2:
            raise ValueError("population_size must be at least 2.")
        if max_generations < 1:
            raise ValueError("max_generations must be at least 1.")
        if elitism_count < 0 or elitism_count >= population_size:
            raise ValueError("elitism_count must be in [0, population_size - 1].")

        rng = random.Random(seed)
        graph = build_graph(puzzle)

        if len(graph.edges) == 0:
            runtime_seconds = perf_counter() - start_time
            return SolverResult(
                success=False,
                solution={},
                runtime_seconds=runtime_seconds,
                nodes_explored=0,
                backtracks=0,
                constraint_checks=0,
                message="No candidate edges found for this puzzle.",
                metadata={"candidate_edges": 0, "islands": len(puzzle.islands)},
            )

        population = initialize_population(
            graph=graph,
            population_size=population_size,
            rng=rng,
            w_degree=w_degree,
            w_cross=w_cross,
            w_conn=w_conn,
        )

        evaluations_count = len(population)

        best_fitness_history: list[float] = []
        avg_fitness_history: list[float] = []
        violations_history: list[dict[str, Any]] = []
        snapshots: list[dict[str, Any]] = []

        best_overall: dict[str, Any] | None = None
        generations_run = 0

        for generation in range(1, max_generations + 1):
            generations_run = generation

            stats = get_population_stats(population)
            current_best = stats["best"]
            avg_fitness = stats["avg_fitness"]

            improved = (
                best_overall is None
                or current_best["fitness"] > best_overall["fitness"]
            )
            if improved:
                best_overall = {
                    "chromosome": current_best["chromosome"][:],
                    "fitness": current_best["fitness"],
                    "violations": dict(current_best["violations"]),
                }

            best_fitness_history.append(current_best["fitness"])
            avg_fitness_history.append(avg_fitness)
            violations_history.append(dict(current_best["violations"]))

            should_capture = (
                generation == 1
                or improved
                or current_best["fitness"] == 1.0
                or (snapshot_interval > 0 and generation % snapshot_interval == 0)
            )

            if should_capture and (record_snapshots or on_generation is not None):
                current_assignments = chromosome_to_assignments(
                    graph,
                    current_best["chromosome"],
                )
                step_data = {
                    "generation": generation,
                    "fitness": current_best["fitness"],
                    "avg_fitness": avg_fitness,
                    "assignments": current_assignments,
                    "violations": dict(current_best["violations"]),
                    "elapsed_seconds": perf_counter() - start_time,
                }
                if record_snapshots:
                    snapshots.append(step_data)
                if on_generation is not None:
                    on_generation(step_data)

            if progress_interval > 0 and generation % progress_interval == 0:
                elapsed = perf_counter() - start_time
                v = current_best["violations"]
                print(
                    f"[GA PROGRESS] Gen: {generation}/{max_generations} | "
                    f"Best Fitness: {current_best['fitness']:.4f} | "
                    f"Avg: {avg_fitness:.4f} | "
                    f"DegErr: {v['degree_violations']} | "
                    f"Cross: {v['crossings']} | "
                    f"Comp: {v['components']} | "
                    f"Elapsed: {elapsed:.2f}s",
                    flush=True,
                )

            if current_best["fitness"] == 1.0:
                break

            offspring: list[dict[str, Any]] = []
            while len(offspring) < population_size:
                parent1 = select_parent(
                    population,
                    method=selection_method,
                    rng=rng,
                    tournament_size=tournament_size,
                )
                parent2 = select_parent(
                    population,
                    method=selection_method,
                    rng=rng,
                    tournament_size=tournament_size,
                )

                child1, child2 = apply_crossover(
                    parent1,
                    parent2,
                    crossover_rate=crossover_rate,
                    method=crossover_method,
                    rng=rng,
                )

                child1 = apply_mutation(
                    child1,
                    mutation_rate=mutation_rate,
                    method=mutation_method,
                    rng=rng,
                )
                child2 = apply_mutation(
                    child2,
                    mutation_rate=mutation_rate,
                    method=mutation_method,
                    rng=rng,
                )

                if rng.random() < local_search_prob:
                    child1 = self.apply_local_search(child1, graph, config)
                if rng.random() < local_search_prob:
                    child2 = self.apply_local_search(child2, graph, config)

                fit1, details1 = evaluate_fitness(
                    graph, child1, w_degree, w_cross, w_conn
                )
                evaluations_count += 1
                offspring.append(
                    {
                        "chromosome": child1,
                        "fitness": fit1,
                        "violations": details1,
                    }
                )

                if len(offspring) < population_size:
                    fit2, details2 = evaluate_fitness(
                        graph, child2, w_degree, w_cross, w_conn
                    )
                    evaluations_count += 1
                    offspring.append(
                        {
                            "chromosome": child2,
                            "fitness": fit2,
                            "violations": details2,
                        }
                    )

            population = select_survivors(
                current_population=population,
                offspring_population=offspring,
                population_size=population_size,
                elitism_count=elitism_count,
                method=survivor_method,
            )

        runtime_seconds = perf_counter() - start_time
        best_assignments = chromosome_to_assignments(
            graph,
            best_overall["chromosome"],
        )

        is_valid_solution = validate_solution(graph, best_assignments)

        if is_valid_solution:
            message = f"Valid solution found at generation {generations_run}."
        else:
            message = (
                f"Stopped after {generations_run} generations without an exact "
                f"solution (best fitness = {best_overall['fitness']:.4f})."
            )

        return SolverResult(
            success=is_valid_solution,
            solution=best_assignments,
            runtime_seconds=runtime_seconds,
            nodes_explored=evaluations_count,
            backtracks=0,
            constraint_checks=evaluations_count,
            message=message,
            metadata={
                "algorithm": "GA",
                "candidate_edges": len(graph.edges),
                "islands": len(puzzle.islands),
                "crossing_pairs": len(graph.crossing_pairs),
                "generations_run": generations_run,
                "max_generations": max_generations,
                "population_size": population_size,
                "crossover_rate": crossover_rate,
                "mutation_rate": mutation_rate,
                "elitism_count": elitism_count,
                "selection_method": selection_method,
                "crossover_method": crossover_method,
                "mutation_method": mutation_method,
                "survivor_method": survivor_method,
                "seed": seed,
                "best_fitness": best_overall["fitness"],
                "final_violations": best_overall["violations"],
                "best_fitness_history": best_fitness_history,
                "avg_fitness_history": avg_fitness_history,
                "violations_history": violations_history,
                "snapshots": snapshots,
            },
        )