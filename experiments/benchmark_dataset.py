
import csv
import json
import statistics
from pathlib import Path
from collections import defaultdict
from unittest.mock import patch

from src.core.puzzle import Puzzle
from src.algorithms.genetic_algorithm import GeneticAlgorithmSolver
from src.algorithms.memetic_algorithm import (
    MemeticAlgorithmSolver,
    MemeticConfig,
)

BENCHMARK_FILE = Path("experiments/results/benchmark_puzzles.json")
RESULTS_DIR = Path("experiments/results")

RAW_FILE = RESULTS_DIR / "dataset_benchmark_results.csv"
SUMMARY_FILE = RESULTS_DIR / "dataset_benchmark_summary.csv"

TEST_SIZES = [(7, 7), (9, 9), (25, 25)]
SEEDS = [42, 123, 456, 789, 101, 202, 303, 404, 505, 606]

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

FIELDS = [
    "puzzle_id",
    "size",
    "algorithm",
    "seed",
    "success",
    "fitness",
    "runtime",
    "generations",
    "local_search_calls",
]


def run_ga(puzzle, seed):
    solver = GeneticAlgorithmSolver()
    result = solver.solve(
        puzzle,
        config={**CONFIG, "seed": seed},
    )
    return result, 0


def run_ma(puzzle, seed):
    ma_config = MemeticConfig(
        population_size=CONFIG["population_size"],
        generations=CONFIG["max_generations"],
        local_search_rate=0.2,
        local_search_iterations=5,
        elitism=CONFIG["elitism_count"],
        random_seed=seed,
    )

    solver = MemeticAlgorithmSolver(config=ma_config)

    with patch.object(
        solver,
        "_local_search_callback",
        wraps=solver._local_search_callback,
    ) as callback_spy:
        result = solver.solve(
            puzzle,
            config={**CONFIG, "seed": seed},
        )

    return result, callback_spy.call_count


def save_summary(rows):
    grouped = defaultdict(list)

    for row in rows:
        grouped[(row["size"], row["algorithm"])].append(row)

    fields = [
        "size",
        "algorithm",
        "runs",
        "success_rate",
        "average_fitness",
        "average_runtime",
        "average_generations",
        "total_ls_calls",
    ]

    with SUMMARY_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for (size, algorithm), group in sorted(grouped.items()):
            writer.writerow({
                "size": size,
                "algorithm": algorithm,
                "runs": len(group),
                "success_rate": (
                    sum(r["success"] for r in group) / len(group) * 100
                ),
                "average_fitness": statistics.mean(
                    r["fitness"] for r in group
                ),
                "average_runtime": statistics.mean(
                    r["runtime"] for r in group
                ),
                "average_generations": statistics.mean(
                    r["generations"] for r in group
                ),
                "total_ls_calls": sum(
                    r["local_search_calls"] for r in group
                ),
            })


def main():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    with BENCHMARK_FILE.open("r", encoding="utf-8") as file:
        records = json.load(file)["puzzles"]

    rows = []

    if RAW_FILE.exists():
        with RAW_FILE.open("r", newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))

        for row in rows:
            row["success"] = row["success"].lower() == "true"
            row["seed"] = int(row["seed"])
            row["fitness"] = float(row["fitness"])
            row["runtime"] = float(row["runtime"])
            row["generations"] = int(row["generations"])
            row["local_search_calls"] = int(
                row["local_search_calls"]
            )

    completed = {
        (r["puzzle_id"], r["algorithm"], r["seed"])
        for r in rows
    }

    print(f"Previously completed runs: {len(completed)}", flush=True)

    for size in TEST_SIZES:
        selected = [
            item for item in records
            if (item["rows"], item["cols"]) == size
        ]

        for record in selected:
            puzzle_id = record["puzzle_id"]

            puzzle = Puzzle.from_problem(
                problem=record["problem"],
                case_id=puzzle_id,
            )

            print(
                f"\n===== {puzzle_id} | {size[0]}x{size[1]} =====",
                flush=True,
            )

            for seed in SEEDS:
                for algorithm, runner in [
                    ("GA", run_ga),
                    ("MA", run_ma),
                ]:
                    key = (puzzle_id, algorithm, seed)

                    if key in completed:
                        print(
                            f"Skipping {algorithm} | Seed={seed}",
                            flush=True,
                        )
                        continue

                    result, ls_calls = runner(puzzle, seed)

                    row = {
                        "puzzle_id": puzzle_id,
                        "size": f"{size[0]}x{size[1]}",
                        "algorithm": algorithm,
                        "seed": seed,
                        "success": result.success,
                        "fitness": result.metadata.get("best_fitness", 0),
                        "runtime": result.runtime_seconds,
                        "generations": result.metadata.get(
                            "generations_run", 0
                        ),
                        "local_search_calls": ls_calls,
                    }

                    # Save each completed run immediately.
                    file_exists = RAW_FILE.exists()

                    with RAW_FILE.open(
                        "a", newline="", encoding="utf-8"
                    ) as file:
                        writer = csv.DictWriter(
                            file, fieldnames=FIELDS
                        )

                        if not file_exists or RAW_FILE.stat().st_size == 0:
                            writer.writeheader()

                        writer.writerow(row)

                    rows.append(row)
                    completed.add(key)

                    save_summary(rows)

                    print(
                        f"{algorithm} | Seed={seed} | "
                        f"Success={row['success']} | "
                        f"Fitness={row['fitness']:.4f} | "
                        f"Time={row['runtime']:.4f}s | "
                        f"Generations={row['generations']} | "
                        f"LS Calls={ls_calls}",
                        flush=True,
                    )

    save_summary(rows)

    print("\n========== BENCHMARK FINISHED ==========")
    print(f"Completed runs: {len(rows)}")
    print(f"Raw results: {RAW_FILE}")
    print(f"Summary: {SUMMARY_FILE}")


if __name__ == "__main__":
    main()
