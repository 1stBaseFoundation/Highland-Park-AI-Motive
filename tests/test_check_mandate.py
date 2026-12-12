"""Behaviour tests for the mandate genericity checker."""

from pathlib import Path

import pytest

from tools.check_mandate import check_file, collect_paths, main

VALID_MANDATE = """# Seat

## Owns
Stage work.

## Picks up work
A handoff message.

## Passes work on
A complete handoff.

## Says no when
The evidence is missing.
"""


def write_mandate(tmp_path: Path, text: str = VALID_MANDATE) -> Path:
    path = tmp_path / "seat.md"
    path.write_text(text, encoding="utf-8")
    return path


def kinds(path: Path) -> list[str]:
    return [finding.kind for finding in check_file(path)]


def test_valid_mandate_has_no_findings(tmp_path: Path) -> None:
    assert check_file(write_mandate(tmp_path)) == []


def test_missing_section_is_reported(tmp_path: Path) -> None:
    path = write_mandate(tmp_path, VALID_MANDATE.replace("## Says no when\n", ""))
    assert "missing-section" in kinds(path)


def test_duplicate_section_is_reported(tmp_path: Path) -> None:
    path = write_mandate(tmp_path, VALID_MANDATE + "\n## Owns\nMore work.\n")
    assert "duplicate-section" in kinds(path)


def test_endpoint_path_is_reported(tmp_path: Path) -> None:
    path = write_mandate(
        tmp_path,
        VALID_MANDATE.replace("Stage work.", "The detail lives at /tasks/{id}."),
    )
    assert "endpoint-path" in kinds(path)


def test_status_code_is_reported(tmp_path: Path) -> None:
    path = write_mandate(
        tmp_path,
        VALID_MANDATE.replace("Stage work.", "Return HTTP 404 errors."),
    )
    assert "status-code" in kinds(path)


@pytest.mark.parametrize(
    "field",
    ["`task_id`", "`taskId`", "`task.id`"],
)
def test_field_name_shapes_are_reported(tmp_path: Path, field: str) -> None:
    path = write_mandate(
        tmp_path,
        VALID_MANDATE.replace("Stage work.", f"Use {field} here."),
    )
    assert "field-name" in kinds(path)


def test_absolute_word_is_reported(tmp_path: Path) -> None:
    path = write_mandate(
        tmp_path,
        VALID_MANDATE.replace("Stage work.", "Use the best route."),
    )
    assert "absolute-word" in kinds(path)


def test_collect_paths_expands_directory_and_reports_missing(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = write_mandate(tmp_path)
    assert collect_paths([str(tmp_path), str(path) + ".missing"]) == [path]
    assert "missing path" in capsys.readouterr().err


def test_main_returns_zero_for_clean_mandates(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = write_mandate(tmp_path)
    assert main([str(path)]) == 0
    assert "checked 1 files, 0 findings" in capsys.readouterr().out


def test_main_returns_one_for_findings(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = write_mandate(tmp_path, "# Seat\n")
    assert main([str(path)]) == 1
    assert "missing-section" in capsys.readouterr().out


def test_main_returns_one_when_no_files_are_found(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    assert main([str(empty)]) == 1
    assert "no mandate files found" in capsys.readouterr().err
