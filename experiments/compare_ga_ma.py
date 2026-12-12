
import csv
from pathlib import Path
from statistics import mean
from unittest.mock import patch

from src.core.puzzle import Puzzle
from src.algorithms.genetic_algorithm import GeneticAlgorithmSolver
from src.algorithms.memetic_algorithm import (
    MemeticAlgorithmSolver,
    MemeticConfig,
)


PUZZLES = {
    "Easy": """
    5 5
    2 - 4 - 2
    - - - - -
    1 - 3 - 1
    - - - - -
    - - 1 - -
    """,

    "Crossing Test": """
    5 5
    3 - 4 - 2
    - - - - -
    3 - - - 3
    - - - - -
    2 - 4 - 3
    """,

    "Medium": """
    7 7
    3 - - 3 - - 3
    - - - - - - -
    4 - 4 - - 3 -
    - - - - - - -
    - - 3 - - 4 4
    - - - - - - -
    3 - - 3 - - 3
    """,
}


SEEDS = [42, 123, 456, 789, 101, 202, 303, 404, 505, 606]

COMMON_CONFIG = {
    "population_size": 80,
    "max_generations": 100,
    "crossover_rate": 0.85,
    "mutation_rate": 0.08,
    "elitism_count": 2,
    "selection_method": "rank",
    "crossover_method": "uniform",
    "mutation_method": "random_reset",
    "survivor_method": "generational",
}

LOCAL_SEARCH_RATE = 0.2
LOCAL_SEARCH_ITERATIONS = 10

OUTPUT_DIR = Path("experiments") / "results"


def run_experiment(puzzle, algorithm, seed):
    config = {
        **COMMON_CONFIG,
        "seed": seed,
    }

    callback_calls = 0

    if algorithm == "GA":
        solver = GeneticAlgorithmSolver()
        result = solver.solve(puzzle, config=config)

    else:
        ma_config = MemeticConfig(
            population_size=COMMON_CONFIG["population_size"],
            generations=COMMON_CONFIG["max_generations"],
            local_search_rate=LOCAL_SEARCH_RATE,
            local_search_iterations=LOCAL_SEARCH_ITERATIONS,
            elitism=COMMON_CONFIG["elitism_count"],
            random_seed=seed,
        )

        solver = MemeticAlgorithmSolver(config=ma_config)

        # Count actual executions of the Local Search callback.
        with patch.object(
            solver,
            "_local_search_callback",
            wraps=solver._local_search_callback,
        ) as callback_spy:
            result = solver.solve(puzzle, config=config)
            callback_calls = callback_spy.call_count

    return {
        "success": result.success,
        "fitness": result.metadata.get("best_fitness", 0.0),
        "runtime": result.runtime_seconds,
        "generations": result.metadata.get("generations_run", 0),
        "local_search_calls": callback_calls,
    }


def save_results(results):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save individual experiment runs.
    details_file = OUTPUT_DIR / "ga_ma_results.csv"

    detail_fields = [
        "puzzle",
        "algorithm",
        "seed",
        "success",
        "fitness",
        "runtime",
        "generations",
        "local_search_calls",
    ]

    with details_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=detail_fields)
        writer.writeheader()
        writer.writerows(results)

    # Calculate and save summary statistics.
    summary = []

    for puzzle_name in PUZZLES:
        for algorithm in ["GA", "MA"]:
            group = [
                item for item in results
                if item["puzzle"] == puzzle_name
                and item["algorithm"] == algorithm
            ]

            summary.append({
                "puzzle": puzzle_name,
                "algorithm": algorithm,
                "runs": len(group),
                "success_rate": (
                    sum(item["success"] for item in group)
                    / len(group)
                ) * 100,
                "avg_fitness": mean(
                    item["fitness"] for item in group
                ),
                "avg_runtime": mean(
                    item["runtime"] for item in group
                ),
                "avg_generations": mean(
                    item["generations"] for item in group
                ),
                "total_local_search_calls": sum(
                    item["local_search_calls"] for item in group
                ),
                "avg_local_search_calls": mean(
                    item["local_search_calls"] for item in group
                ),
            })

    summary_file = OUTPUT_DIR / "ga_ma_summary.csv"

    summary_fields = [
        "puzzle",
        "algorithm",
        "runs",
        "success_rate",
        "avg_fitness",
        "avg_runtime",
        "avg_generations",
        "total_local_search_calls",
        "avg_local_search_calls",
    ]

    with summary_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=summary_fields)
        writer.writeheader()
        writer.writerows(summary)

    return summary, details_file, summary_file


def main():
    results = []

    total_runs = len(PUZZLES) * 2 * len(SEEDS)
    current_run = 0

    print(f"Starting experiments: {total_runs} runs\n")

    for puzzle_name, problem in PUZZLES.items():
        puzzle = Puzzle.from_problem(
            problem=problem,
            case_id=puzzle_name,
        )

        for algorithm in ["GA", "MA"]:
            for seed in SEEDS:
                current_run += 1

                result = run_experiment(
                    puzzle,
                    algorithm,
                    seed,
                )

                record = {
                    "puzzle": puzzle_name,
                    "algorithm": algorithm,
                    "seed": seed,
                    **result,
                }

                results.append(record)

                print(
                    f"[{current_run}/{total_runs}] "
                    f"{puzzle_name} | {algorithm} | Seed={seed} | "
                    f"Success={result['success']} | "
                    f"Fitness={result['fitness']:.4f} | "
                    f"Runtime={result['runtime']:.4f}s | "
                    f"Generations={result['generations']} | "
                    f"LS Calls={result['local_search_calls']}"
                )

    summary, details_file, summary_file = save_results(results)

    print("\n========== FINAL SUMMARY ==========")

    for item in summary:
        print(
            f"{item['puzzle']} | {item['algorithm']} | "
            f"Success Rate={item['success_rate']:.1f}% | "
            f"Avg Fitness={item['avg_fitness']:.4f} | "
            f"Avg Runtime={item['avg_runtime']:.4f}s | "
            f"Avg Generations={item['avg_generations']:.1f} | "
            f"Total LS Calls={item['total_local_search_calls']}"
        )

    print("\nCSV files saved successfully:")
    print(details_file)
    print(summary_file)


if __name__ == "__main__":
    main()
