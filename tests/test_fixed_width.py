"""Tests for fixed_width.py: one test class for each function."""

import pytest

import fixed_width as fw
from error_log import FatalFileError


class TestReadField:
    def test_trims_spaces_around_the_field(self):
        assert fw.read_field("  bob   ", 0, 8) == "bob"

    def test_reads_only_the_requested_slice(self):
        assert fw.read_field("abcdefghij", 3, 4) == "defg"

    def test_start_past_the_end_gives_empty_string(self):
        assert fw.read_field("abc", 10, 5) == ""


class TestReadMoney:
    def test_valid_number(self):
        assert fw.read_money("000123.45", 0, 9, "Some File") == 123.45

    def test_number_inside_a_longer_line(self):
        assert fw.read_money("bob   0010.50", 6, 7, "Some File") == 10.5

    def test_not_a_number_raises_fatal_error_naming_file_and_text(self):
        with pytest.raises(FatalFileError) as error:
            fw.read_money("abc", 0, 3, "Some File")
        assert "Some File" in str(error.value)
        assert "'abc'" in str(error.value)

    def test_empty_field_raises_fatal_error(self):
        with pytest.raises(FatalFileError):
            fw.read_money("   ", 0, 3, "Some File")


class TestPadText:
    def test_pads_with_spaces_on_the_right(self):
        assert fw.pad_text("ab", 5) == "ab   "

    def test_text_already_the_right_width_is_unchanged(self):
        assert fw.pad_text("abcde", 5) == "abcde"

    def test_text_longer_than_width_is_not_cut(self):
        assert fw.pad_text("abcdefgh", 5) == "abcdefgh"


class TestFormatMoney:
    def test_credit_width(self):
        assert fw.format_money(1000, 9) == "001000.00"

    def test_price_width(self):
        assert fw.format_money(10, 6) == "010.00"

    def test_rounds_to_two_decimals(self):
        assert fw.format_money(1.234, 9) == "000001.23"

    def test_zero(self):
        assert fw.format_money(0, 9) == "000000.00"


class TestIsEndLine:
    def test_end_marker_with_padding_is_an_end_line(self):
        assert fw.is_end_line("END".ljust(28), 15) is True

    def test_normal_line_is_not_an_end_line(self):
        assert fw.is_end_line("alice           FS 000100.00", 15) is False

    def test_only_the_first_field_is_checked(self):
        # END appears after the first 15 characters, so this is not the end line.
        assert fw.is_end_line("alice           END", 15) is False


class TestReadLines:
    def test_returns_lines_without_newlines(self, tmp_path):
        path = tmp_path / "f.txt"
        path.write_text("one\ntwo\n")
        assert fw.read_lines(str(path), "F") == ["one", "two"]

    def test_empty_file_gives_empty_list(self, tmp_path):
        path = tmp_path / "f.txt"
        path.write_text("")
        assert fw.read_lines(str(path), "F") == []

    def test_missing_file_raises_fatal_error_naming_file_and_path(self, tmp_path):
        missing = str(tmp_path / "nope.txt")
        with pytest.raises(FatalFileError) as error:
            fw.read_lines(missing, "My File")
        assert "My File" in str(error.value)
        assert missing in str(error.value)


class TestWriteLines:
    def test_writes_one_line_per_item_with_newlines(self, tmp_path):
        path = tmp_path / "out.txt"
        fw.write_lines(str(path), ["a", "b"])
        assert path.read_text() == "a\nb\n"

    def test_empty_list_creates_an_empty_file(self, tmp_path):
        path = tmp_path / "out.txt"
        fw.write_lines(str(path), [])
        assert path.read_text() == ""
