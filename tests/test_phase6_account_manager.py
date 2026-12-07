"""Exercise the existing AM rules through the compiled Front End."""

from pathlib import Path
import sys

import pytest

from phase6_support import (ROOT, SEED, SESSION_END, STATE_NAMES, account_row,
                            phase6_frontend, run_program)


@pytest.fixture
def manager_state(tmp_path):
    accounts = tmp_path / STATE_NAMES[0]
    seed = SEED[0].read_bytes()
    accounts.write_bytes((account_row("manager1", "AM", 0) + "\n").encode("ascii") + seed)
    return (accounts, *SEED[1:])


def run_frontend(frontend, state, output, commands, user="manager1"):
    result = run_program(frontend, *state, output,
                         stdin=f"login\n{user}\n{commands}logout\n")
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout, output.read_text().splitlines()


@pytest.mark.parametrize("commands, message, records", [
    ("listaccounts\n", "manager1 - AM - $0.00", []),
    ("create\nnewuser\nFS\n", "User 'newuser' created successfully.",
     ["01 " + account_row("newuser", "FS", 0)]),
    ("create\nnewmanager\nAM\n", "User 'newmanager' created successfully.",
     ["01 " + account_row("newmanager", "AM", 0)]),
    ("delete\nseller1\n", "Associated games for sale removed.",
     ["02 " + account_row("seller1", "SS", 200)]),
    ("addcredit\n25.00\nbuyer1\nlistaccounts\n", "buyer1 - BS - $325.00",
     ["06 " + account_row("buyer1", "BS", 25)]),
    ("refund\nbuyer1\nseller1\n5.00\nlistaccounts\n", "seller1 - SS - $195.00",
     [f"05 {'buyer1':15} {'seller1':15} {5:09.2f}"]),
    ("search\nparkadmin\n", "Users:\n  parkadmin\n", []),
], ids=["list", "create-standard", "create-am", "delete-and-cancel", "target-credit",
        "refund", "privileged-search"])
def test_manager_allowed_operations(phase6_frontend, manager_state, tmp_path,
                                    commands, message, records):
    console, transactions = run_frontend(
        phase6_frontend, manager_state, tmp_path / "transactions.txt", commands)
    assert "manager1 (account-manager)" in console
    assert message in console
    assert "Error:" not in console
    assert transactions == [*records, SESSION_END]


@pytest.mark.parametrize("commands, message", [
    ("create\nnewadmin\nAA\n", "account managers cannot create admin accounts."),
    ("delete\nadmin1\n", "account managers cannot delete admin accounts."),
    ("delete\nmanager1\n", "cannot delete the currently logged in user."),
    ("buy\nHollow_Knight\nseller1\n", "insufficient privileges for 'buy'."),
    ("sell\nNew_Game\n10.00\n", "insufficient privileges for 'sell'."),
], ids=["create-aa", "delete-aa", "delete-self", "buy", "sell"])
def test_manager_denied_operations(phase6_frontend, manager_state, tmp_path, commands, message):
    console, transactions = run_frontend(
        phase6_frontend, manager_state, tmp_path / "transactions.txt", commands + "listaccounts\n")
    assert f"Error: {message}" in console
    for row in ("admin1 - AA - $1000.00", "manager1 - AM - $0.00", "seller1 - SS - $200.00"):
        assert row in console
    assert "newadmin -" not in console
    assert transactions == [SESSION_END]


def test_regular_user_cannot_find_manager_without_listing(
        phase6_frontend, manager_state, tmp_path):
    console, transactions = run_frontend(
        phase6_frontend, manager_state, tmp_path / "transactions.txt", "search\nmanager1\n",
        user="buyer1")
    assert "Users:\n  (none)\n" in console
    assert transactions == [SESSION_END]


def test_manager_created_by_admin_survives_backend_round_trip(phase6_frontend, tmp_path):
    daily = tmp_path / "transactions.txt"
    _, transactions = run_frontend(
        phase6_frontend, SEED, daily, "create\nnewmanager\nAM\n", user="admin1")
    assert transactions == ["01 " + account_row("newmanager", "AM", 0), SESSION_END]

    updated = tuple(tmp_path / filename for filename in STATE_NAMES)
    backend = run_program(Path(sys.executable), "-B", ROOT / "back_end" / "main.py",
                          *SEED, daily, *updated)
    assert (backend.returncode, backend.stdout, backend.stderr) == (0, "", "")
    assert account_row("newmanager", "AM", 0) in updated[0].read_text().splitlines()
    console, transactions = run_frontend(
        phase6_frontend, updated, tmp_path / "reload.txt", "listaccounts\n", user="newmanager")
    assert "newmanager (account-manager)" in console
    assert "newmanager - AM - $0.00" in console
    assert transactions == [SESSION_END]
