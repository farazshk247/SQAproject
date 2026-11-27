"""Tests for game_file.py: one test class for each GameFile method."""

import pytest

import helpers as h
from error_log import FatalFileError
from game_file import GameFile
from models import Game


@pytest.fixture
def loaded(tmp_path):
    """A GameFile loaded from a normal file: Halo and Doom by bob, Tetris by alice."""
    path = h.write_file(tmp_path / "games.txt", [
        h.game_line("Halo", "bob", 10.0),
        h.game_line("Doom", "bob", 20.0),
        h.game_line("Tetris", "alice", 5.5),
        h.GAME_END,
    ])
    games = GameFile()
    games.load(path)
    return games


class TestInit:
    def test_starts_empty(self):
        assert GameFile().games == {}


class TestLoad:
    def test_reads_every_game_before_the_end_line(self, loaded):
        assert list(loaded.games) == ["Halo", "Doom", "Tetris"]
        assert loaded.games["Tetris"].price == 5.5
        assert loaded.games["Doom"].seller == "bob"

    def test_file_with_only_the_end_line_gives_no_games(self, tmp_path):
        games = GameFile()
        games.load(h.write_file(tmp_path / "g.txt", [h.GAME_END]))
        assert games.games == {}

    def test_missing_end_line_raises_fatal_error(self, tmp_path):
        path = h.write_file(tmp_path / "g.txt", [h.game_line("Halo", "bob", 10.0)])
        with pytest.raises(FatalFileError, match="missing END line"):
            GameFile().load(path)

    def test_bad_price_raises_fatal_error(self, tmp_path):
        bad = f"{'Halo':<25} {'bob':<15} xxxxxx"
        path = h.write_file(tmp_path / "g.txt", [bad, h.GAME_END])
        with pytest.raises(FatalFileError, match="not a valid amount"):
            GameFile().load(path)

    def test_missing_file_raises_fatal_error(self, tmp_path):
        with pytest.raises(FatalFileError, match="unable to open"):
            GameFile().load(str(tmp_path / "nope.txt"))

    def test_loading_again_replaces_the_old_games(self, loaded, tmp_path):
        path = h.write_file(tmp_path / "g2.txt", [h.game_line("Pong", "carol", 1.0), h.GAME_END])
        loaded.load(path)
        assert list(loaded.games) == ["Pong"]


class TestParseLine:
    def test_builds_a_game(self):
        game = GameFile().parse_line(h.game_line("Halo Infinite", "bob", 59.99))
        assert (game.name, game.seller, game.price) == ("Halo Infinite", "bob", 59.99)


class TestFormatLine:
    def test_matches_the_fixed_width_layout(self):
        line = GameFile().format_line(Game("Halo", "bob", 10.0))
        assert line == h.game_line("Halo", "bob", 10.0)
        assert len(line) == 48

    def test_round_trips_with_parse_line(self):
        games = GameFile()
        parsed = games.parse_line(games.format_line(Game("Doom", "bob", 20.0)))
        assert (parsed.name, parsed.seller, parsed.price) == ("Doom", "bob", 20.0)


class TestSave:
    def test_writes_each_game_then_the_end_line(self, loaded, tmp_path):
        out = tmp_path / "new_games.txt"
        loaded.save(str(out))
        assert out.read_text().splitlines() == [
            h.game_line("Halo", "bob", 10.0),
            h.game_line("Doom", "bob", 20.0),
            h.game_line("Tetris", "alice", 5.5),
            h.GAME_END,
        ]

    def test_end_line_has_zero_filled_price_column(self, tmp_path):
        out = tmp_path / "new_games.txt"
        GameFile().save(str(out))
        end_line = out.read_text().splitlines()[0]
        assert end_line.startswith("END")
        assert end_line.endswith("000000")
        assert len(end_line) == 48

    def test_saved_file_can_be_loaded_again(self, loaded, tmp_path):
        out = str(tmp_path / "new_games.txt")
        loaded.save(out)
        again = GameFile()
        again.load(out)
        assert list(again.games) == ["Halo", "Doom", "Tetris"]


class TestFind:
    def test_returns_the_game_when_it_exists(self, loaded):
        assert loaded.find("Halo").price == 10.0

    def test_returns_none_when_it_does_not_exist(self, loaded):
        assert loaded.find("Missing Game") is None


class TestAdd:
    def test_new_game_can_be_found_afterwards(self, loaded):
        loaded.add(Game("Pong", "carol", 1.0))
        assert loaded.find("Pong").seller == "carol"


class TestRemoveBySeller:
    def test_removes_every_game_by_that_seller(self, loaded):
        loaded.remove_by_seller("bob")
        assert list(loaded.games) == ["Tetris"]

    def test_seller_with_no_games_changes_nothing(self, loaded):
        loaded.remove_by_seller("nobody")
        assert list(loaded.games) == ["Halo", "Doom", "Tetris"]
