"""Regression tests for account balances that will be written to the accounts file."""

import pytest

from transaction_processor import TransactionProcessor


class TestAccountCreditLimits:
    @pytest.mark.parametrize("amount", [-0.01, 999999.01])
    def test_create_rejects_credit_outside_the_allowed_range(self, world, make_record, capsys, amount):
        accounts, _, _, _ = world
        processor = TransactionProcessor(*world)

        processor.apply_create(make_record("01", username="carol", user_type="FS", amount=amount))

        assert (accounts.find("carol"), capsys.readouterr().out) == (
            None, "ERROR: transaction 01 - starting credit is out of range\n")

    def test_create_accepts_the_maximum_starting_credit(self, world, make_record, capsys):
        accounts, _, _, _ = world
        processor = TransactionProcessor(*world)

        processor.apply_create(make_record("01", username="carol", user_type="FS", amount=999999.0))

        assert accounts.format_line(accounts.find("carol")) == "carol           FS 999999.00"
        assert capsys.readouterr().out == ""

    @pytest.mark.parametrize("code, fields, recipient, payer, amount", [
        ("04", {"buyer": "alice", "seller": "bob", "game_name": "Halo"}, "bob", "alice", 10.0),
        ("05", {"buyer": "alice", "seller": "bob"}, "alice", "bob", 1.0),
        ("06", {"username": "alice", "user_type": "FS"}, "alice", "bob", 1.0),
    ])
    @pytest.mark.parametrize("over_limit", [False, True], ids=["at-limit", "over-limit"])
    def test_transaction_preserves_the_account_file_width(
            self, world, make_record, capsys, code, fields, recipient, payer, amount, over_limit):
        accounts, _, collection, _ = world
        processor = TransactionProcessor(*world)
        receiver, sender = accounts.find(recipient), accounts.find(payer)
        receiver.credit = 1000000.00 - amount - (0.0 if over_limit else 0.01)
        before = (receiver.credit, sender.credit, list(collection.entries))

        processor.apply(make_record(code, amount=amount, **fields))

        if over_limit:
            assert (receiver.credit, sender.credit, collection.entries, capsys.readouterr().out) == (
                *before, f"ERROR: transaction {code} - account credit exceeds the file limit\n")
        else:
            assert accounts.format_line(receiver)[19:] == "999999.99"
            assert len(accounts.format_line(receiver)) == 28
            assert capsys.readouterr().out == ""
