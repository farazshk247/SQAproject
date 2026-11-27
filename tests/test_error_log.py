"""Tests for error_log.py: the ErrorLog messages and the FatalFileError exception."""

import pytest

from error_log import ErrorLog, FatalFileError


class TestReportConstraint:
    def test_prints_code_and_message(self, capsys):
        ErrorLog().report_constraint("01", "user 'x' already exists")
        assert capsys.readouterr().out == "ERROR: transaction 01 - user 'x' already exists\n"


class TestReportFatal:
    def test_prints_fatal_line(self, capsys):
        ErrorLog().report_fatal("Some File: missing END line")
        assert capsys.readouterr().out == "ERROR: fatal - Some File: missing END line\n"


class TestReportUsage:
    def test_prints_plain_error_line(self, capsys):
        ErrorLog().report_usage("usage: main.py ...")
        assert capsys.readouterr().out == "ERROR: usage: main.py ...\n"


class TestFatalFileError:
    def test_is_an_exception_and_keeps_its_message(self):
        with pytest.raises(Exception) as error:
            raise FatalFileError("bad file")
        assert isinstance(error.value, FatalFileError)
        assert str(error.value) == "bad file"
