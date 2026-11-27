"""Tests for backend_app.py: one test class for each BackEndApp method.

The "inputs" fixture writes a small set of the four input files:
    accounts:    alice (FS, 100.00), bob (SS, 50.00)
    games:       Halo (bob, 10.00)
    collection:  empty
    daily file:  alice buys Halo from bob for 10.00, alice adds 5.00 credit, carol is created,
                 carol is created a second time (rule break), carol puts Pong up for sale
"""

import os
from pathlib import Path

import pytest

import helpers as h
from account_file import AccountFile
from backend_app import BackEndApp, EXPECTED_ARGUMENT_COUNT
from collection_file import CollectionFile
from daily_transaction_file import DailyTransactionFile
from error_log import ErrorLog
from game_file import GameFile

DAILY = [
    h.buy_record("Halo", "bob", "alice", 10.0),
    h.account_record("06", "alice", "FS", 5.0),
    h.account_record("01", "carol", "BS", 20.0),
    h.account_record("01", "carol", "BS", 99.0),     # same name again, must be rejected
    h.sell_record("Pong", "carol", 3.0),
]


@pytest.fixture
def inputs(tmp_path):
    """Write the four input files and return all seven command-line paths."""
    paths = [
        h.write_file(tmp_path / "accounts.txt", [
            h.account_line("alice", "FS", 100.0), h.account_line("bob", "SS", 50.0), h.ACCOUNT_END]),
        h.write_file(tmp_path / "games.txt", [h.game_line("Halo", "bob", 10.0), h.GAME_END]),
        h.write_file(tmp_path / "collection.txt", [h.COLLECTION_END]),
        h.write_file(tmp_path / "daily.txt", DAILY),
        str(tmp_path / "new_accounts.txt"),
        str(tmp_path / "new_games.txt"),
        str(tmp_path / "new_collection.txt"),
    ]
    return paths


def read(path):
    with open(path) as f:
        return f.read().splitlines()


class TestInit:
    def test_creates_an_empty_copy_of_every_file_and_the_error_log(self):
        app = BackEndApp()
        assert isinstance(app.accounts, AccountFile) and app.accounts.users == {}
        assert isinstance(app.games, GameFile) and app.games.games == {}
        assert isinstance(app.collection, CollectionFile) and app.collection.entries == []
        assert isinstance(app.daily_transactions, DailyTransactionFile)
        assert isinstance(app.error_log, ErrorLog)


class TestLoadFiles:
    def test_reads_all_four_input_files(self, inputs):
        app = BackEndApp()
        app.load_files(*inputs[:4])
        assert list(app.accounts.users) == ["alice", "bob"]
        assert list(app.games.games) == ["Halo"]
        assert app.collection.entries == []
        assert len(app.daily_transactions.get_records()) == 5


class TestProcessTransactions:
    def test_applies_every_record_in_order(self, inputs, capsys):
        app = BackEndApp()
        app.load_files(*inputs[:4])
        app.process_transactions()
        assert app.accounts.find("alice").credit == 95.0     # 100 - 10 + 5
        assert app.accounts.find("bob").credit == 60.0
        assert app.accounts.find("carol").credit == 20.0     # the second create was rejected
        assert list(app.games.games) == ["Halo", "Pong"]
        assert [(e.owner, e.game_name) for e in app.collection.entries] == [("alice", "Halo")]

    def test_reports_the_rule_break_but_keeps_going(self, inputs, capsys):
        app = BackEndApp()
        app.load_files(*inputs[:4])
        app.process_transactions()
        assert capsys.readouterr().out == "ERROR: transaction 01 - user 'carol' already exists\n"
        assert app.games.find("Pong") is not None    # the record after the error still ran

    def test_no_records_changes_nothing(self, tmp_path):
        app = BackEndApp()
        app.process_transactions()
        assert app.accounts.users == {}


class TestSaveFiles:
    def test_writes_the_three_new_files(self, inputs):
        app = BackEndApp()
        app.load_files(*inputs[:4])
        app.process_transactions()
        app.save_files(*inputs[4:])
        assert read(inputs[4]) == [
            h.account_line("alice", "FS", 95.0), h.account_line("bob", "SS", 60.0),
            h.account_line("carol", "BS", 20.0), h.ACCOUNT_END]
        assert read(inputs[5]) == [
            h.game_line("Halo", "bob", 10.0), h.game_line("Pong", "carol", 3.0), h.GAME_END]
        assert read(inputs[6]) == [h.collection_line("Halo", "alice"), h.COLLECTION_END]


class TestStart:
    def test_expected_argument_count_is_seven(self):
        assert EXPECTED_ARGUMENT_COUNT == 7

    @pytest.mark.parametrize("count", [0, 3, 6, 8])
    def test_wrong_number_of_arguments_returns_1_with_usage_message(self, count, capsys):
        assert BackEndApp().start(["x"] * count) == 1
        assert capsys.readouterr().out.startswith("ERROR: usage: main.py")

    def test_full_run_returns_0_and_writes_all_three_files(self, inputs, capsys):
        assert BackEndApp().start(inputs) == 0
        assert all(os.path.exists(p) for p in inputs[4:])
        assert read(inputs[4])[0] == h.account_line("alice", "FS", 95.0)
        assert "ERROR: transaction 01" in capsys.readouterr().out

    def test_malformed_input_returns_1_prints_fatal_and_writes_nothing(self, inputs, capsys):
        # Take the END line off the accounts file so loading fails.
        h.write_file(Path(inputs[0]), [h.account_line("alice", "FS", 100.0)])
        assert BackEndApp().start(inputs) == 1
        assert capsys.readouterr().out == "ERROR: fatal - Current User Accounts File: missing END line\n"
        assert not any(os.path.exists(p) for p in inputs[4:])

    def test_missing_input_file_returns_1(self, inputs, capsys):
        inputs[3] = inputs[3] + ".missing"
        assert BackEndApp().start(inputs) == 1
        assert capsys.readouterr().out.startswith("ERROR: fatal - Daily Transaction File: unable to open")

    def test_unknown_transaction_code_returns_1_and_writes_nothing(self, inputs, capsys):
        h.write_file(Path(inputs[3]), ["77 bad record"])
        assert BackEndApp().start(inputs) == 1
        assert "unknown transaction code" in capsys.readouterr().out
        assert not os.path.exists(inputs[4])
