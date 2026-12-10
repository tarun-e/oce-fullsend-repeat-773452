#!/usr/bin/env python3
"""Summarize passed and failed jobs from a bounded JSON file."""

import argparse
import json
import sys
from typing import Any


MAX_INPUT_BYTES = 1024 * 1024
VALID_STATUSES = {"passed", "failed"}


class InputError(Exception):
    """An input file could not be safely parsed or validated."""


def read_results(path: str) -> list[dict[str, Any]]:
    """Read and validate a JSON array of job result records."""
    try:
        with open(path, "rb") as input_file:
            contents = input_file.read(MAX_INPUT_BYTES + 1)
    except OSError as exc:
        raise InputError("unable to read input file") from exc

    if len(contents) > MAX_INPUT_BYTES:
        raise InputError("input file exceeds the 1 MiB limit")

    try:
        document = json.loads(contents.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise InputError("input is not valid UTF-8 JSON") from exc

    if not isinstance(document, list):
        raise InputError("input must be a JSON array")

    for index, record in enumerate(document):
        if not isinstance(record, dict):
            raise InputError(f"record {index} must be an object")
        if not isinstance(record.get("job"), str) or not record["job"].strip():
            raise InputError(f"record {index} must have a non-empty job name")
        status = record.get("status")
        if not isinstance(status, str) or status not in VALID_STATUSES:
            raise InputError(f"record {index} has an unknown status")

    return document


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Print totals for passed and failed jobs in a JSON file."
    )
    parser.add_argument("file", help="path to a JSON array of job results")
    args = parser.parse_args(argv)

    try:
        records = read_results(args.file)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    totals = {status: 0 for status in ("passed", "failed")}
    for record in records:
        totals[record["status"]] += 1

    for status in ("passed", "failed"):
        print(f"{status}: {totals[status]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
