#!/usr/bin/env python3
"""Sync factory mandates into the working copies and prove they match.

The dev repository is the single source of truth for the seat mandates, the
toy runbook and the runtime plugins. The toy rehearsal, submission and bench
working copies each carry a copy so the seats can read them from their own
working directory. Manual copying has already caused a stale-copy bench, so
this tool copies the files, verifies byte-for-byte equality by SHA-256, and
prunes files in the managed directories that the source no longer owns.

Standard library only.

Exit codes: 0 all copies match, 1 drift or missing copy, 2 bad source path.

Usage:
    python tools/sync_mandates.py --check
    python tools/sync_mandates.py
    python tools/sync_mandates.py --dest K:\\band-work\\result --check
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MANDATES_DIR = "mandates"
RUNBOOK = Path("docs") / "TOY-DISPATCH.md"
RUNBOOK_TARGET = Path("TOY-DISPATCH.md")
PLUGINS_DIR = Path("tools") / "plugins"
PLUGINS_TARGET = Path(".opencode") / "plugins"

# Working copies that carry the mandates on this host. Override with --dest,
# or set BAND_WORK_ROOT to move the parent directory.
DEFAULT_DESTS: tuple[str, ...] = (
    "toy-result",
    "result",
    "1st-build",
)

# Directories whose contents are owned by this tool: a file there that is no
# longer in the source is stale (for example a retired seat mandate) and is
# pruned so a working copy never keeps a deleted role.
MANAGED_DIRS: dict[Path, str] = {
    Path(MANDATES_DIR): "*.md",
    PLUGINS_TARGET: "*.ts",
}

# The submission repository does not carry the practice runbook.
NO_RUNBOOK_DESTS: frozenset[str] = frozenset({"result"})


@dataclass(frozen=True)
class Copy:
    """One source file and where it belongs inside a destination."""

    label: str
    source: Path
    target: Path


@dataclass(frozen=True)
class Result:
    """One comparison or copy outcome."""

    label: str
    destination: Path
    status: str
    detail: str = ""


def sha256(path: Path) -> str:
    """Return the hex SHA-256 of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect_sources(source_root: Path) -> list[Copy]:
    """Return the mandate files and the runbook, sorted by label."""
    mandates = sorted((source_root / MANDATES_DIR).glob("*.md"))
    copies = [
        Copy(
            label=f"{MANDATES_DIR}/{path.name}",
            source=path,
            target=Path(MANDATES_DIR) / path.name,
        )
        for path in mandates
    ]
    runbook = source_root / RUNBOOK
    if runbook.is_file():
        copies.append(
            Copy(label=RUNBOOK.as_posix(), source=runbook, target=RUNBOOK_TARGET)
        )
    plugins_dir = source_root / PLUGINS_DIR
    if plugins_dir.is_dir():
        copies.extend(
            Copy(
                label=f"{PLUGINS_DIR.as_posix()}/{path.name}",
                source=path,
                target=PLUGINS_TARGET / path.name,
            )
            for path in sorted(plugins_dir.glob("*.ts"))
        )
    return copies


def copies_for(copies: list[Copy], destination: Path) -> list[Copy]:
    """Drop the practice runbook for destinations that do not carry it."""
    if destination.name in NO_RUNBOOK_DESTS:
        return [copy for copy in copies if copy.target != RUNBOOK_TARGET]
    return copies


def stale_targets(destination: Path, copies: list[Copy]) -> list[Path]:
    """Return managed files in a destination that no source copy owns."""
    expected = {copy.target for copy in copies_for(copies, destination)}
    stale: list[Path] = []
    for directory, pattern in MANAGED_DIRS.items():
        folder = destination / directory
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob(pattern)):
            relative = directory / path.name
            if relative not in expected:
                stale.append(relative)
    return stale


def check(destination: Path, copies: list[Copy]) -> list[Result]:
    """Compare each source with its copy without writing anything."""
    results: list[Result] = []
    for copy in copies_for(copies, destination):
        target = destination / copy.target
        if not target.is_file():
            results.append(Result(copy.label, destination, "MISSING"))
        elif sha256(copy.source) == sha256(target):
            results.append(Result(copy.label, destination, "MATCH"))
        else:
            results.append(Result(copy.label, destination, "DIFFER"))
    results.extend(
        Result(relative.as_posix(), destination, "STALE")
        for relative in stale_targets(destination, copies)
    )
    return results


def sync(destination: Path, copies: list[Copy]) -> list[Result]:
    """Copy each source into the destination, verify, and prune stale files."""
    results: list[Result] = []
    for copy in copies_for(copies, destination):
        target = destination / copy.target
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(copy.source, target)
        status = "COPIED" if sha256(copy.source) == sha256(target) else "COPY-FAILED"
        results.append(Result(copy.label, destination, status))
    for relative in stale_targets(destination, copies):
        (destination / relative).unlink()
        results.append(Result(relative.as_posix(), destination, "PRUNED"))
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Copy the seat mandates and toy runbook into the working copies and verify SHA-256 equality.",
    )
    parser.add_argument(
        "--dest",
        action="append",
        default=[],
        metavar="PATH",
        help="destination working copy; repeatable (default: the three band-work copies)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="copy nothing; report drift and exit 1 if any copy differs or is missing",
    )
    parser.add_argument(
        "--source-root",
        default=str(REPO_ROOT),
        metavar="PATH",
        help="repository holding mandates/ and the runbook (default: this repo)",
    )
    parser.add_argument(
        "--default-root",
        default=r"K:\band-work",
        metavar="PATH",
        help="parent directory of the default destinations",
    )
    args = parser.parse_args(argv)

    source_root = Path(args.source_root)
    if not (source_root / MANDATES_DIR).is_dir():
        print(f"no mandates directory at {source_root / MANDATES_DIR}", file=sys.stderr)
        return 2

    copies = collect_sources(source_root)
    if not copies:
        print(f"no mandate files found in {source_root / MANDATES_DIR}", file=sys.stderr)
        return 2

    destinations = (
        [Path(value) for value in args.dest]
        if args.dest
        else [Path(args.default_root) / name for name in DEFAULT_DESTS]
    )

    results: list[Result] = []
    for destination in destinations:
        if not destination.is_dir():
            results.append(Result("*", destination, "MISSING-DEST"))
            continue
        results.extend(check(destination, copies) if args.check else sync(destination, copies))

    failures = [
        result
        for result in results
        if result.status not in {"MATCH", "COPIED", "PRUNED"}
    ]
    width = max((len(result.label) for result in results), default=0)
    for result in results:
        print(f"{result.status:<12} {result.label:<{width}}  {result.destination}")

    verb = "match" if args.check else "copied"
    total = len(results) - len(failures)
    print(f"{total}/{len(results)} copies {verb}; {len(failures)} failed")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
