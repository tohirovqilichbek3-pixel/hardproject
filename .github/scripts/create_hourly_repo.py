#!/usr/bin/env python3
"""Generate a small Python starter project and publish it as a new public repo."""

from __future__ import annotations

import argparse
import os
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path


PROJECTS = (
    {
        "slug": "tip-calculator",
        "title": "Tip Calculator",
        "description": "A small Python utility for calculating a tip and splitting a bill.",
        "source": '''def calculate_tip(bill: float, percentage: float) -> float:
    if bill < 0 or percentage < 0:
        raise ValueError("Bill and percentage must not be negative.")
    return bill * percentage / 100


def split_bill(total: float, people: int) -> float:
    if total < 0 or people < 1:
        raise ValueError("Total must be non-negative and people must be positive.")
    return total / people


if __name__ == "__main__":
    bill = 48.00
    tip = calculate_tip(bill, 18)
    print(f"Tip: ${tip:.2f}")
    print(f"Each person pays: ${(bill + tip) / 3:.2f}")
''',
        "tests": '''import unittest

from main import calculate_tip, split_bill


class TipCalculatorTests(unittest.TestCase):
    def test_calculates_tip(self):
        self.assertAlmostEqual(calculate_tip(50, 20), 10)

    def test_splits_bill(self):
        self.assertAlmostEqual(split_bill(60, 3), 20)

    def test_rejects_negative_bill(self):
        with self.assertRaises(ValueError):
            calculate_tip(-1, 10)


if __name__ == "__main__":
    unittest.main()
''',
    },
    {
        "slug": "temperature-converter",
        "title": "Temperature Converter",
        "description": "A small Python utility for converting between Celsius and Fahrenheit.",
        "source": '''def celsius_to_fahrenheit(celsius: float) -> float:
    return celsius * 9 / 5 + 32


def fahrenheit_to_celsius(fahrenheit: float) -> float:
    return (fahrenheit - 32) * 5 / 9


if __name__ == "__main__":
    temperature = 25
    print(f"{temperature} C = {celsius_to_fahrenheit(temperature):.1f} F")
''',
        "tests": '''import unittest

from main import celsius_to_fahrenheit, fahrenheit_to_celsius


class TemperatureConverterTests(unittest.TestCase):
    def test_converts_celsius_to_fahrenheit(self):
        self.assertAlmostEqual(celsius_to_fahrenheit(0), 32)

    def test_converts_fahrenheit_to_celsius(self):
        self.assertAlmostEqual(fahrenheit_to_celsius(212), 100)


if __name__ == "__main__":
    unittest.main()
''',
    },
    {
        "slug": "word-counter",
        "title": "Word Counter",
        "description": "A small Python utility for counting words and character frequencies.",
        "source": '''from collections import Counter


def count_words(text: str) -> int:
    return len(text.split())


def character_frequencies(text: str) -> dict[str, int]:
    return dict(Counter(character.lower() for character in text if character.isalpha()))


if __name__ == "__main__":
    sample = "Small tools can solve useful problems."
    print(f"Words: {count_words(sample)}")
    print(f"Letters: {character_frequencies(sample)}")
''',
        "tests": '''import unittest

from main import character_frequencies, count_words


class WordCounterTests(unittest.TestCase):
    def test_counts_words(self):
        self.assertEqual(count_words("one two three"), 3)

    def test_counts_letters_without_case(self):
        self.assertEqual(character_frequencies("Aa!"), {"a": 2})


if __name__ == "__main__":
    unittest.main()
''',
    },
)


def write_project(destination: Path, now: datetime) -> tuple[str, str]:
    hour_number = int(now.timestamp() // 3600)
    project = PROJECTS[hour_number % len(PROJECTS)]
    timestamp = now.strftime("%Y%m%d-%H")
    repository_name = f"hourly-{project['slug']}-{timestamp}"

    readme = f"""# {project['title']}

{project['description']}

## Run

```bash
python main.py
```

## Test

```bash
python -m unittest
```

Generated for the UTC hour starting at {now.strftime("%Y-%m-%d %H:00")}.
"""
    (destination / "README.md").write_text(readme, encoding="utf-8")
    (destination / "main.py").write_text(project["source"], encoding="utf-8")
    (destination / "test_main.py").write_text(project["tests"], encoding="utf-8")
    return repository_name, project["description"]


def publish_project(repository_name: str, description: str, directory: Path) -> None:
    owner = os.environ.get("REPO_OWNER")
    if not owner:
        raise RuntimeError("REPO_OWNER must be configured.")
    if not os.environ.get("GH_TOKEN"):
        raise RuntimeError(
            "GH_REPO_TOKEN is missing. Add it as the GH_REPO_TOKEN Actions secret."
        )

    commands = (
        ["git", "init", "--initial-branch=main"],
        ["git", "config", "user.name", "github-actions[bot]"],
        ["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"],
        ["git", "add", "."],
        ["git", "commit", "-m", "Create generated project"],
        [
            "gh",
            "repo",
            "create",
            f"{owner}/{repository_name}",
            "--public",
            "--description",
            description,
            "--source",
            str(directory),
            "--remote",
            "origin",
            "--push",
        ],
    )
    for command in commands:
        subprocess.run(command, cwd=directory, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Generate the project locally without creating a GitHub repository.",
    )
    args = parser.parse_args()
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)

    with tempfile.TemporaryDirectory(prefix="hourly-project-") as temporary_directory:
        project_directory = Path(temporary_directory)
        repository_name, description = write_project(project_directory, now)
        if args.preview:
            print(f"{repository_name}: {description}")
            print("Generated files: README.md, main.py, test_main.py")
            return
        publish_project(repository_name, description, project_directory)
        print(f"Created https://github.com/{os.environ['REPO_OWNER']}/{repository_name}")


if __name__ == "__main__":
    main()
