"""The CLI takes whole flag names only (public #63 follow-up): before,
argparse read `--yes` as --yes-live and `--no-c` as --no-confirm, so a short
typed command could turn a new agent's checks off."""

import sys

import pytest

from freefall.cli import build_parser


@pytest.mark.parametrize(
    "argv",
    [
        ["run", "--text", "x", "--li"],
        ["run", "--text", "x", "--live", "--yes"],
        ["run", "--text", "x", "--no-c"],
        ["run", "--te", "x"],
        ["notes", "add", "Mail", "x", "--j"],
    ],
)
def test_a_flag_prefix_is_an_error(argv, capsys):
    with pytest.raises(SystemExit) as exc:
        build_parser().parse_args(argv)
    assert exc.value.code == 2
    assert "unrecognized arguments" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("launcher", "expected"),
    [
        (["skydiver-for-windows.exe"], "skydiver-for-windows"),
        (["personal-assist-win.exe"], "freefall"),
        (["freefall.exe"], "freefall"),
        ([], "freefall"),
    ],
)
def test_launcher_version(launcher, expected, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", launcher)
    with pytest.raises(SystemExit) as exc:
        build_parser().parse_args(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.split()[0] == expected


def test_whole_flags_still_parse():
    args = build_parser().parse_args(["run", "--text", "x", "--live", "--yes-live", "--no-confirm"])
    assert args.live and args.yes_live and args.text == "x"
