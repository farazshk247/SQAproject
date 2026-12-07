"""Regression tests for conflicting records in a merged Daily file."""

import pytest

from models import UserAccount
from transaction_processor import TransactionProcessor


def purchase(make_record, **overrides):
    fields = {"game_name": "Halo", "seller": "bob", "buyer": "alice", "amount": 10.0}
    return make_record("04", **(fields | overrides))


def assert_unchanged_purchase_state(world, buyer_credit, seller_credit, ownership):
    accounts, _, collection, _ = world
    assert (accounts.find("alice").credit, accounts.find("bob").credit,
            [(e.owner, e.game_name) for e in collection.entries]) == (
        buyer_credit, seller_credit, ownership)


def test_duplicate_purchase_across_sessions_charges_once_and_keeps_replaying(
        world, make_record, capsys):
    processor = TransactionProcessor(*world)
    for record in (purchase(make_record), make_record("00"), purchase(make_record),
                   make_record("00"), make_record("06", username="alice", amount=5.0)):
        processor.apply(record)

    assert_unchanged_purchase_state(world, 95.0, 60.0, [("alice", "Doom"), ("alice", "Halo")])
    assert capsys.readouterr().out == "ERROR: transaction 04 - buyer already owns 'Halo'\n"


def test_purchase_of_game_already_in_starting_collection_is_rejected(world, make_record, capsys):
    TransactionProcessor(*world).apply(purchase(make_record, game_name="Doom", amount=20.0))

    assert_unchanged_purchase_state(world, 100.0, 50.0, [("alice", "Doom")])
    assert capsys.readouterr().out == "ERROR: transaction 04 - buyer already owns 'Doom'\n"


def test_two_different_buyers_can_buy_the_same_listing(world, make_record, capsys):
    accounts, games, collection, _ = world
    accounts.add(UserAccount("carol", "BS", 50.0))
    processor = TransactionProcessor(*world)
    processor.apply(purchase(make_record))
    processor.apply(purchase(make_record, buyer="carol"))

    assert_unchanged_purchase_state(
        world, 90.0, 70.0, [("alice", "Doom"), ("alice", "Halo"), ("carol", "Halo")])
    assert accounts.find("carol").credit == 40.0
    assert games.find("Halo").seller == "bob"
    assert capsys.readouterr().out == ""


def test_sell_after_earlier_session_deletes_seller_is_rejected(world, make_record, capsys):
    accounts, games, _, _ = world
    processor = TransactionProcessor(*world)
    processor.apply(make_record("02", username="bob"))
    processor.apply(make_record("00"))
    processor.apply(make_record("03", game_name="New_Game", seller="bob", amount=10.0))

    assert accounts.find("bob") is None
    assert list(games.games) == ["Tetris"]
    assert capsys.readouterr().out == "ERROR: transaction 03 - seller 'bob' does not exist\n"


@pytest.mark.parametrize("change, message", [
    ("cancelled", "game 'Halo' is not available"),
    ("seller", "listing for 'Halo' no longer matches seller or price"),
    ("price", "listing for 'Halo' no longer matches seller or price"),
])
def test_stale_purchase_cannot_charge_for_cancelled_or_replaced_listing(
        world, make_record, capsys, change, message):
    accounts, games, _, _ = world
    processor = TransactionProcessor(*world)
    processor.apply(make_record("02", username="bob"))
    processor.apply(make_record("01", username="bob", user_type="SS", amount=50.0))
    if change != "cancelled":
        processor.apply(make_record(
            "03", game_name="Halo", seller="alice" if change == "seller" else "bob",
            amount=11.0 if change == "price" else 10.0))
    processor.apply(make_record("00"))
    processor.apply(purchase(make_record))

    assert_unchanged_purchase_state(world, 100.0, 50.0, [("alice", "Doom")])
    assert accounts.find("bob") is not None
    assert capsys.readouterr().out == f"ERROR: transaction 04 - {message}\n"
