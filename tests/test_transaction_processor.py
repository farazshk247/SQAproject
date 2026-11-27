"""Tests for transaction_processor.py: one test class for each TransactionProcessor method.

The "world" fixture (see conftest.py) has alice (FS, 100.00) and bob (SS, 50.00),
the games Halo (bob, 10.00), Doom (bob, 20.00) and Tetris (alice, 5.00), and alice owns Doom.
"""

import pytest

from transaction_processor import TransactionProcessor


@pytest.fixture
def processor(world):
    accounts, games, collection, error_log = world
    return TransactionProcessor(accounts, games, collection, error_log)


def owners(collection):
    return [(e.owner, e.game_name) for e in collection.entries]


class TestInit:
    def test_keeps_the_files_and_error_log(self, world):
        accounts, games, collection, error_log = world
        p = TransactionProcessor(accounts, games, collection, error_log)
        assert (p.accounts, p.games, p.collection, p.error_log) == (accounts, games, collection, error_log)

    def test_has_a_handler_for_every_transaction_code(self, processor):
        assert set(processor.handlers) == {"00", "01", "02", "03", "04", "05", "06"}


class TestApply:
    def test_sends_the_record_to_the_handler_for_its_code(self, processor, make_record):
        seen = []
        processor.handlers["04"] = seen.append
        record = make_record("04")
        processor.apply(record)
        assert seen == [record]

    def test_real_handler_is_used_end_to_end(self, processor, world, make_record):
        processor.apply(make_record("06", username="alice", amount=25.0))
        assert world[0].find("alice").credit == 125.0


class TestReject:
    def test_prints_a_constraint_error_with_the_code(self, processor, make_record, capsys):
        processor.reject(make_record("03"), "game 'X' already exists")
        assert capsys.readouterr().out == "ERROR: transaction 03 - game 'X' already exists\n"


class TestApplyEndOfSession:
    def test_changes_nothing_and_prints_nothing(self, processor, world, make_record, capsys):
        accounts, games, collection, _ = world
        processor.apply_end_of_session(make_record("00", username="alice", user_type="FS", amount=0.0))
        assert (list(accounts.users), list(games.games), len(collection.entries)) == (["alice", "bob"], ["Halo", "Doom", "Tetris"], 1)
        assert capsys.readouterr().out == ""


class TestApplyCreate:
    def test_adds_the_new_account_with_type_and_credit(self, processor, world, make_record):
        processor.apply_create(make_record("01", username="carol", user_type="BS", amount=20.0))
        carol = world[0].find("carol")
        assert (carol.user_type, carol.credit) == ("BS", 20.0)

    def test_existing_username_is_rejected_and_account_untouched(self, processor, world, make_record, capsys):
        processor.apply_create(make_record("01", username="alice", user_type="AA", amount=999.0))
        alice = world[0].find("alice")
        assert (alice.user_type, alice.credit) == ("FS", 100.0)
        assert capsys.readouterr().out == "ERROR: transaction 01 - user 'alice' already exists\n"


class TestApplyDelete:
    def test_removes_the_account_and_every_game_it_sells(self, processor, world, make_record):
        processor.apply_delete(make_record("02", username="bob", user_type="SS", amount=50.0))
        accounts, games, _, _ = world
        assert accounts.find("bob") is None
        assert list(games.games) == ["Tetris"]

    def test_other_users_and_games_are_untouched(self, processor, world, make_record):
        processor.apply_delete(make_record("02", username="bob"))
        assert world[0].find("alice").credit == 100.0

    def test_unknown_user_is_rejected_and_nothing_changes(self, processor, world, make_record, capsys):
        processor.apply_delete(make_record("02", username="nobody"))
        assert list(world[0].users) == ["alice", "bob"]
        assert list(world[1].games) == ["Halo", "Doom", "Tetris"]
        assert capsys.readouterr().out == "ERROR: transaction 02 - user 'nobody' does not exist\n"


class TestApplySell:
    def test_adds_the_game_for_sale(self, processor, world, make_record):
        processor.apply_sell(make_record("03", game_name="Pong", seller="alice", amount=3.0))
        pong = world[1].find("Pong")
        assert (pong.seller, pong.price) == ("alice", 3.0)

    def test_existing_game_name_is_rejected_and_game_untouched(self, processor, world, make_record, capsys):
        processor.apply_sell(make_record("03", game_name="Halo", seller="alice", amount=99.0))
        halo = world[1].find("Halo")
        assert (halo.seller, halo.price) == ("bob", 10.0)
        assert capsys.readouterr().out == "ERROR: transaction 03 - game 'Halo' already exists\n"


class TestApplyBuy:
    def test_moves_the_price_from_buyer_to_seller(self, processor, world, make_record):
        processor.apply_buy(make_record("04", game_name="Halo", seller="bob", buyer="alice", amount=10.0))
        assert world[0].find("alice").credit == 90.0
        assert world[0].find("bob").credit == 60.0

    def test_adds_the_game_to_the_buyers_collection(self, processor, world, make_record):
        processor.apply_buy(make_record("04", game_name="Halo", seller="bob", buyer="alice", amount=10.0))
        assert owners(world[2]) == [("alice", "Doom"), ("alice", "Halo")]

    def test_missing_buyer_is_rejected_and_nothing_changes(self, processor, world, make_record, capsys):
        processor.apply_buy(make_record("04", game_name="Halo", seller="bob", buyer="ghost", amount=10.0))
        assert world[0].find("bob").credit == 50.0
        assert len(world[2].entries) == 1
        assert capsys.readouterr().out == "ERROR: transaction 04 - buyer or seller does not exist\n"

    def test_missing_seller_is_rejected_and_nothing_changes(self, processor, world, make_record, capsys):
        processor.apply_buy(make_record("04", game_name="Halo", seller="ghost", buyer="alice", amount=10.0))
        assert world[0].find("alice").credit == 100.0
        assert len(world[2].entries) == 1
        assert "buyer or seller does not exist" in capsys.readouterr().out

    def test_both_missing_is_rejected(self, processor, world, make_record, capsys):
        processor.apply_buy(make_record("04", game_name="Halo", seller="x", buyer="y", amount=10.0))
        assert "buyer or seller does not exist" in capsys.readouterr().out


class TestApplyRefund:
    def test_moves_the_amount_from_seller_back_to_buyer(self, processor, world, make_record):
        processor.apply_refund(make_record("05", buyer="alice", seller="bob", amount=15.0))
        assert world[0].find("alice").credit == 115.0
        assert world[0].find("bob").credit == 35.0

    def test_missing_buyer_is_rejected_and_nothing_changes(self, processor, world, make_record, capsys):
        processor.apply_refund(make_record("05", buyer="ghost", seller="bob", amount=15.0))
        assert world[0].find("bob").credit == 50.0
        assert capsys.readouterr().out == "ERROR: transaction 05 - buyer or seller does not exist\n"

    def test_missing_seller_is_rejected_and_nothing_changes(self, processor, world, make_record, capsys):
        processor.apply_refund(make_record("05", buyer="alice", seller="ghost", amount=15.0))
        assert world[0].find("alice").credit == 100.0
        assert "buyer or seller does not exist" in capsys.readouterr().out


class TestApplyAddCredit:
    def test_adds_the_amount_to_the_balance(self, processor, world, make_record):
        processor.apply_add_credit(make_record("06", username="bob", user_type="SS", amount=12.5))
        assert world[0].find("bob").credit == 62.5

    def test_unknown_user_is_rejected_and_nothing_changes(self, processor, world, make_record, capsys):
        processor.apply_add_credit(make_record("06", username="nobody", amount=12.5))
        assert [u.credit for u in world[0].users.values()] == [100.0, 50.0]
        assert capsys.readouterr().out == "ERROR: transaction 06 - user 'nobody' does not exist\n"
