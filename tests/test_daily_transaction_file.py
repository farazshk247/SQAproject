"""Tests for daily_transaction_file.py: one test class for each method.

DailyTransactionFile.load is the method we test for PATH COVERAGE (the other
methods are tested for statement coverage). Its control flow is:

    records = []
    for line in read_lines(path):          # read_lines can raise (file won't open)
        if line is blank:   continue       # decision A
        if line starts END: break          # decision B
        records.append(parse_line(line))   # parse_line can raise (bad line)

Every path through that, counting the loop running 0, 1 and several times, is
listed below with the test that walks it:

    P1   file can't be opened                      -> raises          test_p1
    P2   loop runs 0 times (empty file)            -> []              test_p2
    P3   blank line only                           -> []              test_p3
    P4   one record, then the file ends            -> 1 record        test_p4
    P5   END line first                            -> []              test_p5
    P6   record, then END (break)                  -> 1 record        test_p6
    P7   blank, record, END                        -> 1 record        test_p7
    P8   record with an unknown code               -> raises          test_p8
    P9   several records, file ends (loop repeats) -> 3 records       test_p9
    P10  record, blank, record (continue in middle)-> 2 records       test_p10
    P11  records after the END line are never read -> 1 record        test_p11
    P12  load called a second time                 -> old records gone test_p12
"""

import pytest

import helpers as h
from daily_transaction_file import (ADD_CREDIT, BUY, CREATE, DELETE,
                                    END_OF_SESSION, REFUND, SELL,
                                    DailyTransactionFile, TransactionRecord)
from error_log import FatalFileError


class TestTransactionRecordInit:
    def test_starts_with_the_code_and_everything_else_none(self):
        record = TransactionRecord("04")
        assert record.code == "04"
        assert (record.username, record.user_type, record.amount) == (None, None, None)
        assert (record.game_name, record.seller, record.buyer) == (None, None, None)


class TestInit:
    def test_starts_with_no_records(self):
        assert DailyTransactionFile().records == []


class TestParseAccountRecord:
    def test_reads_username_type_and_credit(self):
        record = DailyTransactionFile().parse_account_record(
            CREATE, h.account_record("01", "alice", "FS", 1000.0))
        assert record.code == CREATE
        assert (record.username, record.user_type, record.amount) == ("alice", "FS", 1000.0)

    def test_other_fields_stay_none(self):
        record = DailyTransactionFile().parse_account_record(
            ADD_CREDIT, h.account_record("06", "alice", "FS", 5.0))
        assert (record.game_name, record.seller, record.buyer) == (None, None, None)

    def test_bad_credit_raises_fatal_error(self):
        line = "01 alice           FS abcdefghi"
        with pytest.raises(FatalFileError, match="not a valid amount"):
            DailyTransactionFile().parse_account_record(CREATE, line)


class TestParseSellRecord:
    def test_reads_game_seller_and_price(self):
        record = DailyTransactionFile().parse_sell_record(SELL, h.sell_record("Halo Infinite", "bob", 59.99))
        assert record.code == SELL
        assert (record.game_name, record.seller, record.amount) == ("Halo Infinite", "bob", 59.99)
        assert record.buyer is None


class TestParseBuyRecord:
    def test_reads_game_seller_buyer_and_price(self):
        record = DailyTransactionFile().parse_buy_record(BUY, h.buy_record("Halo", "bob", "alice", 10.0))
        assert record.code == BUY
        assert (record.game_name, record.seller, record.buyer, record.amount) == ("Halo", "bob", "alice", 10.0)


class TestParseRefundRecord:
    def test_reads_buyer_seller_and_amount(self):
        record = DailyTransactionFile().parse_refund_record(REFUND, h.refund_record("alice", "bob", 12.5))
        assert record.code == REFUND
        assert (record.buyer, record.seller, record.amount) == ("alice", "bob", 12.5)
        assert record.game_name is None


class TestFieldWidths:
    """Names that fill their whole field, so a column that is off by one would cut a letter."""

    NAME_15 = "abcdefghijklmno"                 # longest allowed username
    GAME_25 = "abcdefghijklmnopqrstuvwxy"       # longest allowed game name

    def test_account_record_with_a_full_width_username(self):
        record = DailyTransactionFile().parse_line(h.account_record("01", self.NAME_15, "AA", 999999.99))
        assert (record.username, record.user_type, record.amount) == (self.NAME_15, "AA", 999999.99)

    def test_sell_record_with_full_width_game_and_seller(self):
        record = DailyTransactionFile().parse_line(h.sell_record(self.GAME_25, self.NAME_15, 999.99))
        assert (record.game_name, record.seller, record.amount) == (self.GAME_25, self.NAME_15, 999.99)

    def test_buy_record_with_full_width_game_seller_and_buyer(self):
        seller, buyer = self.NAME_15, self.NAME_15[::-1]
        record = DailyTransactionFile().parse_line(h.buy_record(self.GAME_25, seller, buyer, 999.99))
        assert (record.game_name, record.seller, record.buyer, record.amount) == (self.GAME_25, seller, buyer, 999.99)

    def test_refund_record_with_full_width_names(self):
        buyer, seller = self.NAME_15, self.NAME_15[::-1]
        record = DailyTransactionFile().parse_line(h.refund_record(buyer, seller, 999999.99))
        assert (record.buyer, record.seller, record.amount) == (buyer, seller, 999999.99)


class TestParseLine:
    @pytest.mark.parametrize("line, code", [
        (h.account_record("00", "alice", "FS", 0.0), END_OF_SESSION),
        (h.account_record("01", "alice", "FS", 100.0), CREATE),
        (h.account_record("02", "alice", "FS", 100.0), DELETE),
        (h.sell_record("Halo", "bob", 10.0), SELL),
        (h.buy_record("Halo", "bob", "alice", 10.0), BUY),
        (h.refund_record("alice", "bob", 5.0), REFUND),
        (h.account_record("06", "alice", "FS", 5.0), ADD_CREDIT),
    ])
    def test_each_code_gets_a_record_with_that_code(self, line, code):
        assert DailyTransactionFile().parse_line(line).code == code

    def test_codes_with_the_account_layout_share_one_parser(self):
        record = DailyTransactionFile().parse_line(h.account_record("02", "bob", "SS", 50.0))
        assert (record.username, record.user_type, record.amount) == ("bob", "SS", 50.0)

    def test_unknown_code_raises_fatal_error(self):
        with pytest.raises(FatalFileError, match="unknown transaction code"):
            DailyTransactionFile().parse_line("99 something")


class TestGetRecords:
    def test_returns_records_in_file_order(self, tmp_path):
        daily = DailyTransactionFile()
        daily.load(h.write_file(tmp_path / "d.txt", [
            h.account_record("01", "a", "FS", 1.0), h.account_record("06", "a", "FS", 2.0)]))
        assert [r.code for r in daily.get_records()] == ["01", "06"]

    def test_returns_empty_list_before_loading(self):
        assert DailyTransactionFile().get_records() == []


def load_lines(tmp_path, lines):
    """Write lines to a file, load it, and return the DailyTransactionFile."""
    daily = DailyTransactionFile()
    daily.load(h.write_file(tmp_path / "daily.txt", lines))
    return daily


RECORD = h.account_record("01", "alice", "FS", 100.0)
RECORD_2 = h.account_record("06", "bob", "SS", 5.0)
RECORD_3 = h.sell_record("Halo", "bob", 10.0)


class TestLoad:
    """Statement coverage tests for load (the path tests are in the next class)."""

    def test_reads_every_kind_of_record(self, tmp_path):
        daily = load_lines(tmp_path, [
            h.account_record("01", "alice", "FS", 100.0), h.sell_record("Halo", "bob", 10.0),
            h.buy_record("Halo", "bob", "alice", 10.0), h.refund_record("alice", "bob", 3.0),
            h.account_record("00", "alice", "FS", 0.0)])
        assert [r.code for r in daily.records] == ["01", "03", "04", "05", "00"]

    def test_bad_money_in_a_record_raises_fatal_error(self, tmp_path):
        with pytest.raises(FatalFileError):
            load_lines(tmp_path, ["01 alice           FS abcdefghi"])


class TestLoadPathCoverage:
    """One test for each path through DailyTransactionFile.load (see the table at the top)."""

    def test_p1_file_that_cannot_be_opened_raises(self, tmp_path):
        with pytest.raises(FatalFileError, match="unable to open"):
            DailyTransactionFile().load(str(tmp_path / "missing.txt"))

    def test_p2_empty_file_gives_no_records(self, tmp_path):
        assert load_lines(tmp_path, []).records == []

    def test_p3_blank_line_only_gives_no_records(self, tmp_path):
        assert load_lines(tmp_path, ["   "]).records == []

    def test_p4_one_record_and_no_end_line(self, tmp_path):
        assert [r.username for r in load_lines(tmp_path, [RECORD]).records] == ["alice"]

    def test_p5_end_line_first_gives_no_records(self, tmp_path):
        assert load_lines(tmp_path, ["END"]).records == []

    def test_p6_record_then_end_line(self, tmp_path):
        assert len(load_lines(tmp_path, [RECORD, "END"]).records) == 1

    def test_p7_blank_then_record_then_end_line(self, tmp_path):
        assert len(load_lines(tmp_path, ["", RECORD, "END"]).records) == 1

    def test_p8_record_with_unknown_code_raises(self, tmp_path):
        with pytest.raises(FatalFileError, match="unknown transaction code"):
            load_lines(tmp_path, ["77 not a real record"])

    def test_p9_several_records_and_no_end_line(self, tmp_path):
        daily = load_lines(tmp_path, [RECORD, RECORD_2, RECORD_3])
        assert [r.code for r in daily.records] == ["01", "06", "03"]

    def test_p10_blank_line_between_two_records(self, tmp_path):
        daily = load_lines(tmp_path, [RECORD, "", RECORD_2])
        assert [r.code for r in daily.records] == ["01", "06"]

    def test_p11_lines_after_the_end_line_are_not_read(self, tmp_path):
        daily = load_lines(tmp_path, [RECORD, "END", RECORD_2])
        assert [r.code for r in daily.records] == ["01"]

    def test_p12_loading_again_drops_the_old_records(self, tmp_path):
        daily = load_lines(tmp_path, [RECORD, RECORD_2])
        daily.load(h.write_file(tmp_path / "second.txt", [RECORD_3]))
        assert [r.code for r in daily.records] == ["03"]
