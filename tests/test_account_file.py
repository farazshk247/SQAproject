"""Tests for account_file.py: one test class for each AccountFile method."""

import pytest

import helpers as h
from account_file import AccountFile
from error_log import FatalFileError
from models import UserAccount


@pytest.fixture
def loaded(tmp_path):
    """An AccountFile loaded from a normal two-user file."""
    path = h.write_file(tmp_path / "accounts.txt", [
        h.account_line("alice", "FS", 100.0),
        h.account_line("bob", "SS", 50.5),
        h.ACCOUNT_END,
    ])
    accounts = AccountFile()
    accounts.load(path)
    return accounts


class TestInit:
    def test_starts_empty(self):
        assert AccountFile().users == {}


class TestLoad:
    def test_reads_every_account_before_the_end_line(self, loaded):
        assert list(loaded.users) == ["alice", "bob"]
        assert loaded.users["bob"].credit == 50.5
        assert loaded.users["alice"].user_type == "FS"

    def test_stops_reading_at_the_end_line(self, tmp_path):
        path = h.write_file(tmp_path / "a.txt", [
            h.account_line("alice", "FS", 1.0), h.ACCOUNT_END,
            h.account_line("ignored", "FS", 1.0)])
        accounts = AccountFile()
        accounts.load(path)
        assert list(accounts.users) == ["alice"]

    def test_file_with_only_the_end_line_gives_no_accounts(self, tmp_path):
        accounts = AccountFile()
        accounts.load(h.write_file(tmp_path / "a.txt", [h.ACCOUNT_END]))
        assert accounts.users == {}

    def test_missing_end_line_raises_fatal_error(self, tmp_path):
        path = h.write_file(tmp_path / "a.txt", [h.account_line("alice", "FS", 1.0)])
        with pytest.raises(FatalFileError, match="missing END line"):
            AccountFile().load(path)

    def test_bad_credit_raises_fatal_error(self, tmp_path):
        path = h.write_file(tmp_path / "a.txt", ["alice           FS abcdefghi", h.ACCOUNT_END])
        with pytest.raises(FatalFileError, match="not a valid amount"):
            AccountFile().load(path)

    def test_missing_file_raises_fatal_error(self, tmp_path):
        with pytest.raises(FatalFileError, match="unable to open"):
            AccountFile().load(str(tmp_path / "nope.txt"))

    def test_loading_again_replaces_the_old_accounts(self, loaded, tmp_path):
        path = h.write_file(tmp_path / "b.txt", [h.account_line("carol", "BS", 5.0), h.ACCOUNT_END])
        loaded.load(path)
        assert list(loaded.users) == ["carol"]


class TestParseLine:
    def test_builds_a_user_account(self):
        user = AccountFile().parse_line(h.account_line("alice", "AA", 1234.5))
        assert (user.username, user.user_type, user.credit) == ("alice", "AA", 1234.5)


class TestFormatLine:
    def test_matches_the_fixed_width_layout(self):
        line = AccountFile().format_line(UserAccount("alice", "FS", 100.0))
        assert line == h.account_line("alice", "FS", 100.0)
        assert len(line) == 28

    def test_round_trips_with_parse_line(self):
        accounts = AccountFile()
        original = UserAccount("bob", "SS", 7.25)
        parsed = accounts.parse_line(accounts.format_line(original))
        assert (parsed.username, parsed.user_type, parsed.credit) == ("bob", "SS", 7.25)


class TestSave:
    def test_writes_each_account_then_the_end_line(self, loaded, tmp_path):
        out = tmp_path / "new_accounts.txt"
        loaded.save(str(out))
        assert out.read_text().splitlines() == [
            h.account_line("alice", "FS", 100.0),
            h.account_line("bob", "SS", 50.5),
            h.ACCOUNT_END,
        ]

    def test_empty_file_still_gets_an_end_line(self, tmp_path):
        out = tmp_path / "new_accounts.txt"
        AccountFile().save(str(out))
        assert out.read_text() == h.ACCOUNT_END + "\n"

    def test_saved_file_can_be_loaded_again(self, loaded, tmp_path):
        out = str(tmp_path / "new_accounts.txt")
        loaded.save(out)
        again = AccountFile()
        again.load(out)
        assert list(again.users) == ["alice", "bob"]


class TestFind:
    def test_returns_the_account_when_it_exists(self, loaded):
        assert loaded.find("alice").credit == 100.0

    def test_returns_none_when_it_does_not_exist(self, loaded):
        assert loaded.find("nobody") is None


class TestAdd:
    def test_new_account_can_be_found_afterwards(self, loaded):
        loaded.add(UserAccount("carol", "BS", 5.0))
        assert loaded.find("carol").user_type == "BS"

    def test_new_account_goes_at_the_end_of_the_order(self, loaded):
        loaded.add(UserAccount("carol", "BS", 5.0))
        assert list(loaded.users) == ["alice", "bob", "carol"]


class TestRemove:
    def test_removes_an_existing_account(self, loaded):
        loaded.remove("alice")
        assert loaded.find("alice") is None
        assert list(loaded.users) == ["bob"]

    def test_removing_an_unknown_user_raises_key_error(self, loaded):
        # The Back End only calls remove after checking the user exists.
        with pytest.raises(KeyError):
            loaded.remove("nobody")
