
import json
from pathlib import Path
from unittest.mock import patch

from src.core.puzzle import Puzzle
from src.algorithms.genetic_algorithm import GeneticAlgorithmSolver
from src.algorithms.memetic_algorithm import (
    MemeticAlgorithmSolver,
    MemeticConfig,
)


BENCHMARK_FILE = Path(
    "experiments/results/benchmark_puzzles.json"
)

# One puzzle from each size for the initial test.
TEST_SIZES = [(7, 7), (9, 9), (25, 25)]

CONFIG = {
    "population_size": 40,
    "max_generations": 50,
    "crossover_rate": 0.85,
    "mutation_rate": 0.08,
    "elitism_count": 2,
    "selection_method": "rank",
    "crossover_method": "uniform",
    "mutation_method": "random_reset",
    "survivor_method": "generational",
}

SEED = 42


def load_benchmark():
    with BENCHMARK_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)["puzzles"]


def run_ga(puzzle):
    solver = GeneticAlgorithmSolver()

    result = solver.solve(
        puzzle,
        config={**CONFIG, "seed": SEED},
    )

    return result, 0


def run_ma(puzzle):
    ma_config = MemeticConfig(
        population_size=CONFIG["population_size"],
        generations=CONFIG["max_generations"],
        local_search_rate=0.2,
        local_search_iterations=5,
        elitism=CONFIG["elitism_count"],
        random_seed=SEED,
    )

    solver = MemeticAlgorithmSolver(config=ma_config)

    with patch.object(
        solver,
        "_local_search_callback",
        wraps=solver._local_search_callback,
    ) as callback_spy:
        result = solver.solve(
            puzzle,
            config={**CONFIG, "seed": SEED},
        )

    return result, callback_spy.call_count


def main():
    records = load_benchmark()

    print("========== BENCHMARK SMOKE TEST ==========")

    for rows, cols in TEST_SIZES:
        record = next(
            item for item in records
            if item["rows"] == rows and item["cols"] == cols
        )

        puzzle = Puzzle.from_problem(
            problem=record["problem"],
            case_id=record["puzzle_id"],
        )

        print(
            f"\nPuzzle: {record['puzzle_id']} | "
            f"Size: {rows}x{cols} | "
            f"Islands: {record['island_count']}"
        )

        for algorithm, runner in [
            ("GA", run_ga),
            ("MA", run_ma),
        ]:
            result, ls_calls = runner(puzzle)

            print(
                f"{algorithm} | "
                f"Success={result.success} | "
                f"Fitness={result.metadata.get('best_fitness', 0):.4f} | "
                f"Runtime={result.runtime_seconds:.4f}s | "
                f"Generations={result.metadata.get('generations_run', 0)} | "
                f"LS Calls={ls_calls}"
            )


if __name__ == "__main__":
    main()
