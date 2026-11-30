"""Regression tests for purchase and refund balance constraints."""

import pytest

from backend_app import BackEndApp
from models import Game
from transaction_processor import TransactionProcessor


@pytest.fixture
def processor(world):
    return TransactionProcessor(*world)


def owners(collection):
    return [(entry.owner, entry.game_name) for entry in collection.entries]


class TestApplyBuy:
    def test_insufficient_funds_leaves_balances_and_collection_unchanged(
            self, processor, world, make_record, capsys):
        accounts, _, collection, _ = world
        buyer, seller = accounts.find("alice"), accounts.find("bob")
        buyer.credit = 5.0

        processor.apply_buy(make_record(
            "04", game_name="Halo", seller="bob", buyer="alice", amount=10.0))

        assert ((buyer.credit, seller.credit), owners(collection), capsys.readouterr().out) == (
            (5.0, 50.0), [("alice", "Doom")],
            "ERROR: transaction 04 - buyer has insufficient funds\n")

    def test_exact_balance_purchases_the_game(self, processor, world, make_record, capsys):
        accounts, _, collection, _ = world
        buyer, seller = accounts.find("alice"), accounts.find("bob")
        buyer.credit = 10.0

        processor.apply_buy(make_record(
            "04", game_name="Halo", seller="bob", buyer="alice", amount=10.0))

        assert (buyer.credit, seller.credit) == (0.0, 60.0)
        assert owners(collection) == [("alice", "Doom"), ("alice", "Halo")]
        assert capsys.readouterr().out == ""

    def test_sequential_cent_purchases_exhaust_then_exceed_balance(
            self, processor, world, make_record, capsys):
        accounts, games, collection, _ = world
        buyer, seller = accounts.find("alice"), accounts.find("bob")
        buyer.credit = 0.30
        for name, price in [("Pong", 0.10), ("Portal", 0.20), ("Quake", 0.01)]:
            games.add(Game(name, "bob", price))
            processor.apply_buy(make_record(
                "04", game_name=name, seller="bob", buyer="alice", amount=price))

        assert ((buyer.credit, seller.credit), owners(collection), capsys.readouterr().out) == (
            pytest.approx((0.0, 50.30)), [("alice", "Doom"), ("alice", "Pong"), ("alice", "Portal")],
            "ERROR: transaction 04 - buyer has insufficient funds\n")


class TestApplyRefund:
    def test_insufficient_funds_leaves_both_balances_unchanged(
            self, processor, world, make_record, capsys):
        accounts, _, _, _ = world
        buyer, seller = accounts.find("alice"), accounts.find("bob")

        processor.apply_refund(make_record("05", buyer="alice", seller="bob", amount=60.0))

        assert ((buyer.credit, seller.credit), capsys.readouterr().out) == (
            (100.0, 50.0), "ERROR: transaction 05 - seller has insufficient funds\n")

    def test_exact_balance_refunds_the_buyer(self, processor, world, make_record, capsys):
        accounts, _, _, _ = world
        buyer, seller = accounts.find("alice"), accounts.find("bob")

        processor.apply_refund(make_record("05", buyer="alice", seller="bob", amount=50.0))

        assert (buyer.credit, seller.credit) == (150.0, 0.0)
        assert capsys.readouterr().out == ""

    def test_sequential_cent_refunds_exhaust_then_exceed_balance(
            self, processor, world, make_record, capsys):
        accounts, _, _, _ = world
        buyer, seller = accounts.find("alice"), accounts.find("bob")
        seller.credit = 0.30
        for amount in (0.10, 0.20, 0.01):
            processor.apply_refund(make_record("05", buyer="alice", seller="bob", amount=amount))

        assert ((buyer.credit, seller.credit), capsys.readouterr().out) == (
            pytest.approx((100.30, 0.0)), "ERROR: transaction 05 - seller has insufficient funds\n")


class TestProcessTransactions:
    def test_continues_with_valid_credit_after_rejected_purchase(self, world, make_record, capsys):
        app = BackEndApp()
        app.accounts, app.games, app.collection, app.error_log = world
        buyer, seller = app.accounts.find("alice"), app.accounts.find("bob")
        buyer.credit = 5.0
        app.daily_transactions.records = [
            make_record("04", game_name="Halo", seller="bob", buyer="alice", amount=10.0),
            make_record("06", username="alice", user_type="FS", amount=20.0),
        ]

        app.process_transactions()

        assert ((buyer.credit, seller.credit), owners(app.collection), capsys.readouterr().out) == (
            (25.0, 50.0), [("alice", "Doom")],
            "ERROR: transaction 04 - buyer has insufficient funds\n")
