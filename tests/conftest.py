"""Shared setup for every test file.

The Back End modules import each other by plain name (for example
"from models import Game"), so the back_end folder has to be on sys.path
before any test imports them. That is all the first block here does.
"""

import os
import sys

import pytest

BACK_END_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "back_end"))
if BACK_END_DIR not in sys.path:
    sys.path.insert(0, BACK_END_DIR)

from account_file import AccountFile          # noqa: E402
from collection_file import CollectionFile    # noqa: E402
from daily_transaction_file import TransactionRecord  # noqa: E402
from error_log import ErrorLog                # noqa: E402
from game_file import GameFile                # noqa: E402
from models import Game, UserAccount          # noqa: E402


@pytest.fixture
def world():
    """A small in-memory system that the TransactionProcessor tests work on.

    Users:   alice (FS, 100.00), bob (SS, 50.00)
    Games:   Halo (sold by bob, 10.00), Doom (sold by bob, 20.00), Tetris (sold by alice, 5.00)
    Collection: alice owns Doom
    """
    accounts = AccountFile()
    accounts.add(UserAccount("alice", "FS", 100.0))
    accounts.add(UserAccount("bob", "SS", 50.0))

    games = GameFile()
    games.add(Game("Halo", "bob", 10.0))
    games.add(Game("Doom", "bob", 20.0))
    games.add(Game("Tetris", "alice", 5.0))

    collection = CollectionFile()
    collection.add("alice", "Doom")

    return accounts, games, collection, ErrorLog()


@pytest.fixture
def make_record():
    """Build a TransactionRecord with just the fields a test cares about."""
    def build(code, **fields):
        record = TransactionRecord(code)
        for name, value in fields.items():
            setattr(record, name, value)
        return record
    return build
