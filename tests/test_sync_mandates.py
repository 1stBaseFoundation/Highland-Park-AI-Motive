"""Behaviour tests for the mandate sync/verify tool."""

from pathlib import Path

import pytest

from tools.sync_mandates import REPO_ROOT, check, collect_sources, main, sync


def build_source(tmp_path: Path) -> Path:
    """Create a miniature source repo with two mandates and a runbook."""
    root = tmp_path / "source"
    (root / "mandates").mkdir(parents=True)
    (root / "mandates" / "alpha.md").write_text("# Alpha\n", encoding="utf-8")
    (root / "mandates" / "beta.md").write_text("# Beta\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "TOY-DISPATCH.md").write_text("# Runbook\n", encoding="utf-8")
    return root


def build_dest(tmp_path: Path, name: str = "toy-result") -> Path:
    dest = tmp_path / name
    dest.mkdir()
    return dest


def test_collect_sources_lists_mandates_and_runbook(tmp_path: Path) -> None:
    copies = collect_sources(build_source(tmp_path))
    assert [copy.label for copy in copies] == [
        "mandates/alpha.md",
        "mandates/beta.md",
        "docs/TOY-DISPATCH.md",
    ]


def test_sync_copies_every_file_and_verifies(tmp_path: Path) -> None:
    source = build_source(tmp_path)
    dest = build_dest(tmp_path)
    results = sync(dest, collect_sources(source))
    assert {result.status for result in results} == {"COPIED"}
    assert (dest / "mandates" / "alpha.md").read_text(encoding="utf-8") == "# Alpha\n"
    assert (dest / "TOY-DISPATCH.md").is_file()


def test_check_reports_match_after_sync(tmp_path: Path) -> None:
    source = build_source(tmp_path)
    dest = build_dest(tmp_path)
    copies = collect_sources(source)
    sync(dest, copies)
    assert {result.status for result in check(dest, copies)} == {"MATCH"}


def test_check_reports_drift_and_missing(tmp_path: Path) -> None:
    source = build_source(tmp_path)
    dest = build_dest(tmp_path)
    copies = collect_sources(source)
    sync(dest, copies)
    (dest / "mandates" / "alpha.md").write_text("# Changed\n", encoding="utf-8")
    (dest / "mandates" / "beta.md").unlink()
    statuses = {result.label: result.status for result in check(dest, copies)}
    assert statuses["mandates/alpha.md"] == "DIFFER"
    assert statuses["mandates/beta.md"] == "MISSING"
    assert statuses["docs/TOY-DISPATCH.md"] == "MATCH"


def test_submission_copy_skips_the_runbook(tmp_path: Path) -> None:
    source = build_source(tmp_path)
    dest = build_dest(tmp_path, "result")
    results = sync(dest, collect_sources(source))
    assert all("TOY-DISPATCH" not in result.label for result in results)
    assert not (dest / "TOY-DISPATCH.md").exists()


def test_sync_copies_runtime_plugins_into_opencode_plugins(tmp_path: Path) -> None:
    source = build_source(tmp_path)
    plugins = source / "tools" / "plugins"
    plugins.mkdir(parents=True)
    (plugins / "guard.ts").write_text("export default {}\n", encoding="utf-8")
    dest = build_dest(tmp_path, "result")
    results = sync(dest, collect_sources(source))
    labels = {result.label for result in results}
    assert "tools/plugins/guard.ts" in labels
    target = dest / ".opencode" / "plugins" / "guard.ts"
    assert target.read_text(encoding="utf-8") == "export default {}\n"
    assert {result.status for result in check(dest, collect_sources(source))} == {"MATCH"}


def test_sync_prunes_retired_mandates_and_plugins(tmp_path: Path) -> None:
    source = build_source(tmp_path)
    plugins = source / "tools" / "plugins"
    plugins.mkdir(parents=True)
    (plugins / "guard.ts").write_text("export default {}\n", encoding="utf-8")
    dest = build_dest(tmp_path)
    copies = collect_sources(source)
    sync(dest, copies)
    (dest / "mandates" / "timekeeper.md").write_text("# Retired\n", encoding="utf-8")
    (dest / ".opencode" / "plugins" / "old.ts").write_text("old\n", encoding="utf-8")
    (dest / "notes.md").write_text("keep me\n", encoding="utf-8")
    stale = {result.label for result in check(dest, copies) if result.status == "STALE"}
    assert stale == {"mandates/timekeeper.md", ".opencode/plugins/old.ts"}
    results = sync(dest, copies)
    assert {result.label for result in results if result.status == "PRUNED"} == stale
    assert not (dest / "mandates" / "timekeeper.md").exists()
    assert not (dest / ".opencode" / "plugins" / "old.ts").exists()
    assert (dest / "notes.md").read_text(encoding="utf-8") == "keep me\n"
    assert {result.status for result in check(dest, copies)} == {"MATCH"}


def test_collect_sources_includes_runtime_plugins() -> None:
    labels = {copy.label for copy in collect_sources(REPO_ROOT)}
    assert "tools/plugins/rate-limit-guard.ts" in labels
    assert "tools/plugins/coordinator-guard.ts" in labels


def test_main_check_returns_zero_when_copies_match(tmp_path: Path) -> None:
    source = build_source(tmp_path)
    dest = build_dest(tmp_path)
    assert main(["--source-root", str(source), "--dest", str(dest)]) == 0
    assert main(["--source-root", str(source), "--dest", str(dest), "--check"]) == 0


def test_main_check_returns_one_on_drift(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = build_source(tmp_path)
    dest = build_dest(tmp_path)
    assert main(["--source-root", str(source), "--dest", str(dest)]) == 0
    (dest / "mandates" / "alpha.md").write_text("# Changed\n", encoding="utf-8")
    assert main(["--source-root", str(source), "--dest", str(dest), "--check"]) == 1
    assert "DIFFER" in capsys.readouterr().out


def test_main_reports_missing_destination(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = build_source(tmp_path)
    missing = tmp_path / "no-such-dir"
    assert main(["--source-root", str(source), "--dest", str(missing), "--check"]) == 1
    assert "MISSING-DEST" in capsys.readouterr().out


def test_main_rejects_source_without_mandates(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    assert main(["--source-root", str(empty), "--dest", str(tmp_path)]) == 2
    assert "no mandates directory" in capsys.readouterr().err
