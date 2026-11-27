"""Tests for models.py: UserAccount, Game and CollectionEntry."""

from models import CollectionEntry, Game, UserAccount


class TestUserAccount:
    def test_init_stores_fields(self):
        user = UserAccount("alice", "FS", 100.0)
        assert (user.username, user.user_type, user.credit) == ("alice", "FS", 100.0)

    def test_add_credit_increases_balance(self):
        user = UserAccount("alice", "FS", 100.0)
        user.add_credit(25.5)
        assert user.credit == 125.5

    def test_remove_credit_decreases_balance(self):
        user = UserAccount("alice", "FS", 100.0)
        user.remove_credit(40)
        assert user.credit == 60.0


class TestGame:
    def test_init_stores_fields(self):
        game = Game("Halo", "bob", 10.0)
        assert (game.name, game.seller, game.price) == ("Halo", "bob", 10.0)


class TestCollectionEntry:
    def test_init_stores_fields(self):
        entry = CollectionEntry("Halo", "alice")
        assert (entry.game_name, entry.owner) == ("Halo", "alice")
