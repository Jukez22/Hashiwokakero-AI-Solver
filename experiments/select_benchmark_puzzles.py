
import json
import random
from pathlib import Path
from collections import defaultdict

DATA_DIR = Path("data/source/raw")
OUTPUT_DIR = Path("experiments/results")
OUTPUT_FILE = OUTPUT_DIR / "benchmark_puzzles.json"

TARGET_SIZES = {
    (7, 7): 3,
    (9, 9): 3,
    (25, 25): 3,
    (30, 30): 3,
}

RANDOM_SEED = 42


def get_puzzle_size(problem):
    lines = problem.strip().splitlines()
    rows, cols = map(int, lines[0].split())
    return rows, cols


def count_islands(problem):
    lines = problem.strip().splitlines()[1:]
    return sum(
        1
        for line in lines
        for cell in line.split()
        if cell.isdigit()
    )


def load_candidates():
    candidates = defaultdict(list)

    for file_path in sorted(DATA_DIR.glob("*.json")):
        with file_path.open("r", encoding="utf-8") as file:
            dataset = json.load(file)

        for puzzle_id, record in dataset.get("data", {}).items():
            problem = record.get("problem", "").strip()

            if not problem:
                continue

            size = get_puzzle_size(problem)

            if size not in TARGET_SIZES:
                continue

            candidates[size].append({
                "source_file": file_path.name,
                "puzzle_id": puzzle_id,
                "rows": size[0],
                "cols": size[1],
                "island_count": count_islands(problem),
                "problem": problem,
                "reference_solution": record.get("solution", ""),
                "source": record.get("source", ""),
            })

    return candidates


def main():
    rng = random.Random(RANDOM_SEED)
    candidates = load_candidates()

    selected = []

    for size, required_count in TARGET_SIZES.items():
        available = candidates[size]

        if len(available) < required_count:
            raise ValueError(
                f"Not enough puzzles for {size}: "
                f"found {len(available)}, need {required_count}"
            )

        chosen = rng.sample(available, required_count)
        selected.extend(chosen)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_data = {
        "dataset": "SmilingWayne/puzzlekit-dataset - Hashi",
        "selection_seed": RANDOM_SEED,
        "total_selected": len(selected),
        "puzzles": selected,
    }

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(output_data, file, ensure_ascii=False, indent=2)

    print("========== BENCHMARK SELECTION ==========")

    for puzzle in selected:
        print(
            f"{puzzle['rows']}x{puzzle['cols']} | "
            f"{puzzle['puzzle_id']} | "
            f"Islands={puzzle['island_count']} | "
            f"File={puzzle['source_file']}"
        )

    print("\nSelected puzzles:", len(selected))
    print("Saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
