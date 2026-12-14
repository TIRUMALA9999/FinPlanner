"""Phase 4 Slice 4: run all evals, exit 1 if anything fails.

Run from backend/:  uv run python evals/run_all_evals.py
Use this after every RAG change — if the score drops, the change
broke something.
"""

import subprocess
import sys
import os

EVALS_DIR = os.path.dirname(os.path.abspath(__file__))


def run(script):
    print(f"\n=== {script} ===")
    result = subprocess.run(
        [sys.executable, os.path.join(EVALS_DIR, script)],
    )
    return result.returncode == 0


def main():
    results = [
        run("run_retrieval_eval.py"),
        run("run_answer_eval.py"),
    ]
    print()
    if all(results):
        print("ALL EVALS PASSED")
        sys.exit(0)
    print("SOME EVALS FAILED")
    sys.exit(1)


if __name__ == "__main__":
    main()