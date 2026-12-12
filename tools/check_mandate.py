#!/usr/bin/env python3
"""Check mandate files for task-specific detail.

A mandate is a seat's standing instruction. It has to work on the next
project, so it must not name paths, field names, status codes or
comparisons that only make sense for one job. That detail belongs in the
job message posted to the room.

Standard library only. Exit code 0 means no findings; exit code 1 means the
mandate still carries task detail.

Usage:
    python tools/check_mandate.py mandates/planner.md mandates/builder.md
    python tools/check_mandate.py mandates/
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

REQUIRED_SECTIONS: tuple[str, ...] = (
    "## Owns",
    "## Picks up work",
    "## Passes work on",
    "## Says no when",
)

# Words that compare one thing against every other thing, or claim that no
# counter-example exists. A mandate using them is describing one job rather
# than a standing rule.
#
# Deliberately absent: "never" and "always". They state a rule's strength
# rather than a comparison, and a mandate that forbids hiding a failure needs
# them.
ABSOLUTE_WORDS: tuple[str, ...] = (
    "absolutely",
    "best",
    "completely",
    "endless",
    "everything",
    "everyone",
    "everywhere",
    "exclusively",
    "fastest",
    "flawless",
    "forever",
    "greatest",
    "guaranteed",
    "highest",
    "infinite",
    "largest",
    "lowest",
    "optimal",
    "perfect",
    "perfectly",
    "premier",
    "slowest",
    "smallest",
    "totally",
    "ultimate",
    "unbeatable",
    "unlimited",
    "uniquely",
    "unrivaled",
    "whatever",
    "whenever",
    "wherever",
    "whoever",
    "worst",
)


@dataclass(frozen=True)
class Rule:
    """One check: a name, a pattern and how to report a hit."""

    kind: str
    pattern: re.Pattern[str]
    note: str

    def scan(self, text: str) -> list[tuple[int, str]]:
        return [(match.start(), match.group(0)) for match in self.pattern.finditer(text)]


def _endpoint_paths() -> Rule:
    # A path-shaped token: a slash followed by one or more segments. The
    # lookbehind keeps "and/or", "read/write" and the second slash of a URL
    # out of the results.
    pattern = re.compile(
        r"(?<![\w@.\-/])/(?:[A-Za-z0-9_.~%{}-]+)(?:/[A-Za-z0-9_.~%{}*-]+)*"
    )
    return Rule("endpoint-path", pattern, "path belongs in the job message")


def _status_codes() -> Rule:
    pattern = re.compile(
        r"(?:\bHTTP(?:/\d(?:\.\d)?)?\s*[45](?:\d\d|xx)\b)"
        r"|(?:\b[45]\d\d\s+errors?\b)"
        r"|(?:\bstatus\s+code\s*[45]\d\d\b)"
    )
    return Rule("status-code", pattern, "response code belongs in the job message")


def _field_names() -> Rule:
    # A backticked identifier that reads like a field: snake_case, camelCase
    # or a dotted attribute path. The backtick is written as an escape so the
    # pattern stays readable as a regex.
    pattern = re.compile(
        "\x60(?P<token>[A-Za-z_][A-Za-z0-9_]*"
        "(?:_[A-Za-z0-9_]+)+"                    # snake_case
        "|[a-z][A-Za-z0-9]*[A-Z][A-Za-z0-9]*"     # camelCase
        "|[A-Za-z_][A-Za-z0-9_]*(?:\\.[A-Za-z_][A-Za-z0-9_]*)+)\x60"  # dotted
    )
    return Rule("field-name", pattern, "field name belongs in the job message")


def _absolute_words() -> Rule:
    words = "|".join(sorted(ABSOLUTE_WORDS, key=len, reverse=True))
    pattern = re.compile(rf"\b(?:{words})\b", re.IGNORECASE)
    return Rule("absolute-word", pattern, "compare against the job, not everything")


RULES: tuple[Rule, ...] = (
    _endpoint_paths(),
    _status_codes(),
    _field_names(),
    _absolute_words(),
)


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str
    text: str
    note: str

    def render(self) -> str:
        return f"{self.path}:{self.line}: {self.kind}: {self.text} ({self.note})"


def check_sections(path: Path, lines: list[str]) -> list[Finding]:
    """Report missing and duplicated section headings."""
    findings: list[Finding] = []
    for section in REQUIRED_SECTIONS:
        hits = [
            index
            for index, line in enumerate(lines, start=1)
            if line.strip() == section
        ]
        if not hits:
            findings.append(
                Finding(str(path), 1, "missing-section", section, "required heading")
            )
        elif len(hits) > 1:
            findings.append(
                Finding(
                    str(path),
                    hits[1],
                    "duplicate-section",
                    section,
                    "heading appears more than once",
                )
            )
    return findings


def check_file(path: Path) -> list[Finding]:
    """Run every rule over one mandate file."""
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    findings = check_sections(path, lines)
    for rule in RULES:
        for line_number, line in enumerate(lines, start=1):
            for offset, matched in rule.scan(line):
                findings.append(
                    Finding(
                        str(path),
                        line_number,
                        rule.kind,
                        matched.strip(),
                        rule.note,
                    )
                )
    return findings


def collect_paths(targets: list[str]) -> list[Path]:
    """Expand the command line into mandate files."""
    paths: list[Path] = []
    for target in targets:
        candidate = Path(target)
        if candidate.is_dir():
            paths.extend(sorted(p for p in candidate.glob("*.md")))
        elif candidate.exists():
            paths.append(candidate)
        else:
            print(f"missing path: {target}", file=sys.stderr)
    return paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "targets",
        nargs="+",
        help="mandate files or directories containing mandate files",
    )
    args = parser.parse_args(argv)

    paths = collect_paths(args.targets)
    if not paths:
        print("no mandate files found", file=sys.stderr)
        return 1

    findings: list[Finding] = []
    for path in paths:
        findings.extend(check_file(path))

    for finding in findings:
        print(finding.render())

    print(f"checked {len(paths)} files, {len(findings)} findings")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
