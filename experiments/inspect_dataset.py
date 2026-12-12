
import json
from pathlib import Path
from collections import Counter

DATA_DIR = Path("data/source/raw")

total_puzzles = 0
total_with_solutions = 0
size_distribution = Counter()

for file_path in sorted(DATA_DIR.glob("*.json")):
    with file_path.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    puzzles = dataset.get("data", {})

    file_count = len(puzzles)
    total_puzzles += file_count

    solved_count = sum(
        1 for record in puzzles.values()
        if record.get("solution")
    )
    total_with_solutions += solved_count

    for record in puzzles.values():
        problem = record.get("problem", "").strip()

        if not problem:
            continue

        first_line = problem.splitlines()[0].split()

        if len(first_line) >= 2:
            rows, cols = map(int, first_line[:2])
            size_distribution[f"{rows}x{cols}"] += 1

    print(
        f"{file_path.name} | "
        f"Puzzles={file_count} | "
        f"With Solutions={solved_count}"
    )

print("\n========== DATASET SUMMARY ==========")
print("Total Puzzles:", total_puzzles)
print("Puzzles With Solutions:", total_with_solutions)

print("\nPuzzle Size Distribution:")
for size, count in sorted(size_distribution.items()):
    print(f"{size}: {count}")
