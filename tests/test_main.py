"""Tests for main.py: the main function and the script entry point."""

import os
import runpy
import sys

import pytest

import helpers as h
import main as main_module

MAIN_PATH = os.path.join(os.path.dirname(__file__), "..", "back_end", "main.py")


@pytest.fixture
def seven_paths(tmp_path):
    """Seven valid command-line paths (empty but well-formed input files)."""
    return [
        h.write_file(tmp_path / "accounts.txt", [h.ACCOUNT_END]),
        h.write_file(tmp_path / "games.txt", [h.GAME_END]),
        h.write_file(tmp_path / "collection.txt", [h.COLLECTION_END]),
        h.write_file(tmp_path / "daily.txt", []),
        str(tmp_path / "new_accounts.txt"),
        str(tmp_path / "new_games.txt"),
        str(tmp_path / "new_collection.txt"),
    ]


class TestMain:
    def test_valid_arguments_return_0(self, monkeypatch, seven_paths):
        monkeypatch.setattr(sys, "argv", ["main.py"] + seven_paths)
        assert main_module.main() == 0
        assert os.path.exists(seven_paths[4])

    def test_no_arguments_return_1_and_print_usage(self, monkeypatch, capsys):
        monkeypatch.setattr(sys, "argv", ["main.py"])
        assert main_module.main() == 1
        assert "usage" in capsys.readouterr().out


class TestScriptEntryPoint:
    def test_running_the_file_exits_with_the_return_code_of_main(self, monkeypatch, seven_paths):
        monkeypatch.setattr(sys, "argv", [MAIN_PATH] + seven_paths)
        with pytest.raises(SystemExit) as exit_info:
            runpy.run_path(MAIN_PATH, run_name="__main__")
        assert exit_info.value.code == 0

    def test_running_the_file_with_bad_arguments_exits_with_1(self, monkeypatch, capsys):
        monkeypatch.setattr(sys, "argv", [MAIN_PATH])
        with pytest.raises(SystemExit) as exit_info:
            runpy.run_path(MAIN_PATH, run_name="__main__")
        assert exit_info.value.code == 1
