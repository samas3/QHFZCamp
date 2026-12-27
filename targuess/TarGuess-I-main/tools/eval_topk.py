#!/usr/bin/env python3
# Evaluates TarGuess-I guess outputs against a TSV with ground-truth passwords.

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def iter_lines(path: Path) -> list[str]:
    with path.open("r", encoding="utf-8", errors="replace") as f:
        return [line.rstrip("\n") for line in f]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--test-set", type=Path, required=True)
    parser.add_argument("--guess-output", type=Path, required=True)
    parser.add_argument("--per-user", type=int, required=True, help="maximum_guess_num used when guessing")
    parser.add_argument("--k", type=str, default="1,10,100", help="comma-separated K values")
    args = parser.parse_args()

    ks = sorted({int(x) for x in args.k.split(",") if x.strip()})
    if not ks or any(k <= 0 for k in ks):
        raise SystemExit("Invalid --k")

    test_rows = iter_lines(args.test_set)
    guess_rows = iter_lines(args.guess_output)
    n = len(test_rows)

    if n == 0:
        raise SystemExit("Empty test set")

    available_per_user = len(guess_rows) // n
    if available_per_user <= 0:
        raise SystemExit(
            f"Guess output too short: got {len(guess_rows)} lines for {n} users (need at least {n} lines)"
        )

    per_user = min(args.per_user, available_per_user)
    if per_user != args.per_user:
        print(
            f"warning: only {available_per_user} guess lines per user are available; evaluating with per-user={per_user}",
            file=sys.stderr,
        )

    hits = {k: 0 for k in ks}

    for user_index, row in enumerate(test_rows):
        cols = row.split("\t")
        if len(cols) < 2:
            raise SystemExit(f"Bad test row (need at least 2 columns): line {user_index + 1}")
        true_password = cols[1]

        start = user_index * per_user
        guesses = []
        for i in range(per_user):
            guess_line = guess_rows[start + i]
            guess_pwd = guess_line.split("\t", 1)[0]
            guesses.append(guess_pwd)

        for k in ks:
            kk = min(k, per_user)
            if true_password in guesses[:kk]:
                hits[k] += 1

    for k in ks:
        rate = hits[k] / n if n else 0.0
        print(f"top-{k}\t{hits[k]}/{n}\t{rate:.4f}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
