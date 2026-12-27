#!/usr/bin/env python3
# Generates synthetic (fake) PI/password datasets for TarGuess-I labs.

from __future__ import annotations

import argparse
import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path


@dataclass(frozen=True)
class Person:
    email: str
    password: str
    name: str
    gid: str
    username: str
    phone: str
    birthday: str

    def to_tsv_row(self) -> str:
        return "\t".join(
            [
                self.email,
                self.password,
                self.name,
                self.gid,
                self.username,
                self.phone,
                self.birthday,
            ]
        )


FAMILY_NAMES = [
    "li",
    "wang",
    "zhang",
    "liu",
    "chen",
    "yang",
    "zhao",
    "huang",
    "zhou",
    "wu",
]

GIVEN_NAMES = [
    "wei",
    "jun",
    "lei",
    "yan",
    "ming",
    "qiang",
    "na",
    "ting",
    "yu",
    "xin",
]

SYMBOLS = ["!", ".", "_", "@", "+"]


def random_birthday(rng: random.Random, start: date, end: date) -> str:
    delta_days = (end - start).days
    d = start + timedelta(days=rng.randint(0, delta_days))
    return d.strftime("%Y%m%d")


def random_phone(rng: random.Random) -> str:
    prefix = rng.choice(["13", "15", "18", "17"])
    return prefix + "".join(rng.choice("0123456789") for _ in range(9))


def random_gid(rng: random.Random, birthday: str) -> str:
    area = "".join(rng.choice("0123456789") for _ in range(6))
    seq = "".join(rng.choice("0123456789") for _ in range(3))
    checksum = rng.choice("0123456789X")
    return f"{area}{birthday}{seq}{checksum}"


def build_username(rng: random.Random, family: str, given: str) -> str:
    base = family + given
    if rng.random() < 0.25:
        base += str(rng.randint(0, 9999)).zfill(rng.choice([2, 3, 4]))
    return base


def build_name_field(family: str, given: str) -> str:
    # TarGuess-I’s code parses tokens only when it sees spaces; ensure a trailing space.
    return f"{family} {given} "


def choose_password(
    rng: random.Random,
    *,
    username: str,
    email_prefix: str,
    birthday: str,
    family: str,
    given: str,
) -> str:
    birth_y = birthday[:4]
    birth_md = birthday[4:]
    birth_y2 = birthday[2:4]
    birth_last4 = birthday[4:]

    initials = f"{family[0]}{given[0]}"
    name_concat = f"{family}{given}"

    templates: list[tuple[float, str]] = [
        (0.18, birthday),
        (0.10, birth_last4),
        (0.12, username),
        (0.16, username + "123"),
        (0.08, username + birth_last4),
        (0.08, initials + birthday),
        (0.08, name_concat + birth_y2 + birth_md),
        (0.06, email_prefix + birth_y),
        (0.06, rng.choice(SYMBOLS) + birthday),
        (0.08, username + rng.choice(SYMBOLS) + birth_md),
    ]

    pick = rng.random()
    acc = 0.0
    for weight, value in templates:
        acc += weight
        if pick <= acc:
            return value
    return templates[-1][1]


def generate_people(rng: random.Random, n: int) -> list[Person]:
    people: list[Person] = []
    for i in range(n):
        family = rng.choice(FAMILY_NAMES)
        given = rng.choice(GIVEN_NAMES)
        username = build_username(rng, family, given)
        email_prefix = username if rng.random() < 0.75 else f"{family}{given}{i}"
        email = f"{email_prefix}@example.com"
        birthday = random_birthday(rng, date(1990, 1, 1), date(2005, 12, 31))
        phone = random_phone(rng)
        gid = random_gid(rng, birthday)
        name = build_name_field(family, given)
        password = choose_password(
            rng,
            username=username,
            email_prefix=email_prefix,
            birthday=birthday,
            family=family,
            given=given,
        )
        people.append(
            Person(
                email=email,
                password=password,
                name=name,
                gid=gid,
                username=username,
                phone=phone,
                birthday=birthday,
            )
        )
    return people


def write_tsv(path: Path, people: list[Person]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for p in people:
            f.write(p.to_tsv_row())
            f.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=20251227)
    parser.add_argument("--train", type=int, default=500)
    parser.add_argument("--test", type=int, default=120)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "lab_data",
    )
    args = parser.parse_args()

    rng = random.Random(args.seed)

    train_people = generate_people(rng, args.train)
    test_people = generate_people(rng, args.test)

    out_dir: Path = args.out_dir
    write_tsv(out_dir / "train.tsv", train_people)
    write_tsv(out_dir / "test.tsv", test_people)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

