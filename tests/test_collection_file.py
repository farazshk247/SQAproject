"""Tests for collection_file.py: one test class for each CollectionFile method."""

import pytest

import helpers as h
from collection_file import CollectionFile
from error_log import FatalFileError
from models import CollectionEntry


@pytest.fixture
def loaded(tmp_path):
    """A CollectionFile loaded from a normal file: alice owns Halo and Doom, bob owns Halo."""
    path = h.write_file(tmp_path / "collection.txt", [
        h.collection_line("Halo", "alice"),
        h.collection_line("Doom", "alice"),
        h.collection_line("Halo", "bob"),
        h.COLLECTION_END,
    ])
    collection = CollectionFile()
    collection.load(path)
    return collection


class TestInit:
    def test_starts_empty(self):
        assert CollectionFile().entries == []


class TestLoad:
    def test_reads_every_entry_before_the_end_line(self, loaded):
        pairs = [(e.owner, e.game_name) for e in loaded.entries]
        assert pairs == [("alice", "Halo"), ("alice", "Doom"), ("bob", "Halo")]

    def test_file_with_only_the_end_line_gives_no_entries(self, tmp_path):
        collection = CollectionFile()
        collection.load(h.write_file(tmp_path / "c.txt", [h.COLLECTION_END]))
        assert collection.entries == []

    def test_missing_end_line_raises_fatal_error(self, tmp_path):
        path = h.write_file(tmp_path / "c.txt", [h.collection_line("Halo", "alice")])
        with pytest.raises(FatalFileError, match="missing END line"):
            CollectionFile().load(path)

    def test_missing_file_raises_fatal_error(self, tmp_path):
        with pytest.raises(FatalFileError, match="unable to open"):
            CollectionFile().load(str(tmp_path / "nope.txt"))

    def test_loading_again_replaces_the_old_entries(self, loaded, tmp_path):
        path = h.write_file(tmp_path / "c2.txt", [h.collection_line("Pong", "carol"), h.COLLECTION_END])
        loaded.load(path)
        assert [(e.owner, e.game_name) for e in loaded.entries] == [("carol", "Pong")]


class TestParseLine:
    def test_builds_a_collection_entry(self):
        entry = CollectionFile().parse_line(h.collection_line("Halo Infinite", "alice"))
        assert (entry.game_name, entry.owner) == ("Halo Infinite", "alice")


class TestFormatLine:
    def test_matches_the_fixed_width_layout(self):
        line = CollectionFile().format_line(CollectionEntry("Halo", "alice"))
        assert line == h.collection_line("Halo", "alice")
        assert len(line) == 41


class TestSave:
    def test_writes_each_entry_then_the_end_line(self, loaded, tmp_path):
        out = tmp_path / "new_collection.txt"
        loaded.save(str(out))
        assert out.read_text().splitlines() == [
            h.collection_line("Halo", "alice"),
            h.collection_line("Doom", "alice"),
            h.collection_line("Halo", "bob"),
            h.COLLECTION_END,
        ]

    def test_empty_collection_still_gets_an_end_line(self, tmp_path):
        out = tmp_path / "new_collection.txt"
        CollectionFile().save(str(out))
        assert out.read_text() == h.COLLECTION_END + "\n"

    def test_saved_file_can_be_loaded_again(self, loaded, tmp_path):
        out = str(tmp_path / "new_collection.txt")
        loaded.save(out)
        again = CollectionFile()
        again.load(out)
        assert len(again.entries) == 3


class TestAdd:
    def test_adds_an_entry_with_owner_and_game(self, loaded):
        loaded.add("carol", "Pong")
        last = loaded.entries[-1]
        assert (last.owner, last.game_name) == ("carol", "Pong")

    def test_adding_to_an_empty_collection(self):
        collection = CollectionFile()
        collection.add("alice", "Halo")
        assert len(collection.entries) == 1
