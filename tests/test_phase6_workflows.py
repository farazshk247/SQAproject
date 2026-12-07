"""Run the Bash Daily and Weekly scripts with the real Front End and Back End."""

import shutil

import pytest

from phase6_support import (ROOT, SEED, SESSION_END, STATE_NAMES, account_row,
                            buy_row, collection_row, game_row, phase6_frontend, run_workflow)


FIXTURES = ROOT / "test_cases" / "phase6"
WEEK = FIXTURES / "weekly_demo"
HOLLOW = buy_row("Hollow_Knight", "seller1", "buyer1", 10)
ARCADE = game_row("Week_Arcade", "seller1", 30)
PUZZLE = game_row("Week_Puzzle", "fulluser1", 20)


def assert_day(output, inputs, records):
    for index, (source, expected) in enumerate(zip(inputs, records, strict=True), 1):
        session = output / "sessions" / f"session_{index:02}"
        assert (session / "input.txt").read_bytes() == source.read_bytes()
        assert (session / "stdin.txt").read_bytes() == source.read_bytes().replace(b"\r\n", b"\n")
        assert (session / "transactions.txt").read_text().splitlines() == [*expected, SESSION_END]
        console = (session / "console.log").read_text()
        assert "Error:" not in console
        assert console.endswith("Logged out. Daily transaction file written.\n")

    expected_merge = "".join(
        row + "\n" for session in records for row in [*session, SESSION_END]) + SESSION_END + "\n"
    assert (output / "merged_daily_transactions.txt").read_bytes() == expected_merge.encode("ascii")
    assert not (output / "backend.log").read_bytes()
    assert not (output / "state.pending").exists()


def assert_state(output, balances, new_accounts, new_games, new_ownership):
    seed_accounts, seed_games, seed_collection = (p.read_text().splitlines() for p in SEED)
    state = output / "state"
    assert sorted(p.name for p in state.iterdir()) == sorted(STATE_NAMES)
    accounts = [line[:19] + f"{balances[line[:15].strip()]:09.2f}"
                if line[:15].strip() in balances else line for line in seed_accounts[:-1]]
    expected_state = (
        [*accounts, *new_accounts, f"{'END':28}"],
        [*seed_games[:-1], *new_games, f"{'END':42}000000"],
        [*seed_collection[:-1], *new_ownership, f"{'END':41}"],
    )
    for name, expected in zip(STATE_NAMES, expected_state, strict=True):
        assert (state / name).read_text().splitlines() == expected, name


def test_daily_replays_ordered_sessions_and_preserves_crlf_input(phase6_frontend, tmp_path):
    original = [p.read_bytes() for p in SEED]
    create, sell, buy = sorted((FIXTURES / "daily_demo").glob("*.txt"))
    crlf = tmp_path / "listing input CRLF.txt"
    crlf.write_bytes(sell.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    inputs = [buy, crlf, create]  # Explicit argument order differs from filename order.
    output = tmp_path / "Daily output with spaces"
    result = run_workflow("daily.sh", phase6_frontend, output, *inputs)
    assert result.returncode == 0, result.stderr
    game = game_row("Daily_Arcade", "seller1", 12.50)
    manager = account_row("daymanager", "AM", 0)
    assert_day(output, inputs, [[HOLLOW], ["03 " + game], ["01 " + manager]])
    assert_state(output, {"buyer1": 290, "seller1": 210}, [manager], [game],
                 [collection_row("Hollow_Knight", "buyer1")])
    assert [p.read_bytes() for p in SEED] == original


@pytest.mark.parametrize("missing", [True, False], ids=["missing-input", "missing-logout"])
def test_daily_does_not_publish_incomplete_output(phase6_frontend, tmp_path, missing):
    session = tmp_path / "unfinished.txt"
    if not missing:
        session.write_bytes(b"login\nadmin1\ncreate\nunfinished\nFS\n")
    output = tmp_path / "Daily failure"
    result = run_workflow("daily.sh", phase6_frontend, output, session)
    assert result.returncode == 1
    assert not (output / "state").exists()
    assert not (output / "backend.log").exists()
    if missing:
        assert "missing or unreadable" in result.stderr
        assert not output.exists()
    else:
        assert "did not complete exactly one session" in result.stderr
        assert (output / "sessions/session_01/transactions.txt").read_text().splitlines() == [
            "01 " + account_row("unfinished", "FS", 0)]


def test_daily_reports_duplicate_purchase_and_records_only_one_charge(phase6_frontend, tmp_path):
    session = FIXTURES / "daily_demo" / "03_buy_existing_game.txt"
    output = tmp_path / "Duplicate purchase"
    result = run_workflow("daily.sh", phase6_frontend, output, session, session)
    message = "ERROR: transaction 04 - buyer already owns 'Hollow_Knight'"
    assert result.returncode == 1
    assert message in result.stderr
    assert (output / "backend.log").read_text().splitlines() == [message]
    assert not (output / "state").exists()
    for index in (1, 2):
        records = output / "sessions" / f"session_{index:02}" / "transactions.txt"
        assert records.read_text().splitlines() == [HOLLOW, SESSION_END]
    pending = output / "state.pending"
    accounts = (pending / STATE_NAMES[0]).read_text().splitlines()
    assert account_row("buyer1", "BS", 290) in accounts
    assert account_row("seller1", "SS", 210) in accounts
    collection = (pending / STATE_NAMES[2]).read_text().splitlines()
    assert collection.count(collection_row("Hollow_Knight", "buyer1")) == 1


@pytest.mark.parametrize("conflict, message", [
    ("sell-after-delete", "ERROR: transaction 03 - seller 'arkadmin' does not exist"),
    ("buy-after-cancel", "ERROR: transaction 04 - game 'Dark_Souls' is not available"),
    ("buy-after-relist", "ERROR: transaction 04 - listing for 'Dark_Souls' no longer matches seller or price"),
])
def test_daily_rejects_stale_market_activity(phase6_frontend, tmp_path, conflict, message):
    early = tmp_path / "early.txt"
    late = tmp_path / "late.txt"
    admin = "login\nadmin1\ndelete\narkadmin\n"
    if conflict != "sell-after-delete":
        admin += "create\narkadmin\nAA\n"
    if conflict == "buy-after-relist":
        admin += "sell\nDark_Souls\n42.00\n"
    early.write_text(admin + "logout\n", encoding="ascii")
    late.write_text(
        "login\narkadmin\nsell\nOrphan_Game\n10.00\nlogout\n" if conflict == "sell-after-delete"
        else "login\nbuyer1\nbuy\nDark_Souls\narkadmin\nlogout\n", encoding="ascii")
    output = tmp_path / "Stale market activity"
    result = run_workflow("daily.sh", phase6_frontend, output, early, late)
    assert result.returncode == 1
    assert (output / "backend.log").read_text().splitlines() == [message]
    assert message in result.stderr
    assert not (output / "state").exists()

    accounts, games, collection = (
        (output / "state.pending" / name).read_text().splitlines() for name in STATE_NAMES)
    assert account_row("buyer1", "BS", 300) in accounts
    assert account_row("admin1", "AA", 1000) in accounts
    assert (account_row("arkadmin", "AA", 0) in accounts) == (conflict != "sell-after-delete")
    assert [row for row in games if row.startswith(("Dark_Souls ", "Orphan_Game "))] == (
        [game_row("Dark_Souls", "admin1", 42)] if conflict == "buy-after-relist" else [])
    assert collection == SEED[2].read_text().splitlines()


def test_weekly_carries_all_three_files_and_preserves_every_snapshot(phase6_frontend, tmp_path):
    original = [p.read_bytes() for p in SEED]
    output = tmp_path / "Weekly output with spaces"
    result = run_workflow("weekly.sh", phase6_frontend, output, WEEK)
    assert result.returncode == 0, result.stderr
    assert result.stdout.count("Daily complete.") == 5
    assert sorted(path.name for path in output.iterdir()) == [f"day_{n:02}" for n in range(1, 6)]

    manager = account_row("weekmanager", "AM", 0)
    expected_records = [
        [["01 " + manager, "01 " + account_row("weekbuyer", "FS", 0)], ["03 " + ARCADE]],
        [["06 " + account_row("weekbuyer", "FS", 80)], [HOLLOW]],
        [[], [buy_row("Week_Arcade", "seller1", "weekbuyer", 30)]],
        [[f"05 {'weekbuyer':15} {'seller1':15} {5:09.2f}"], ["03 " + PUZZLE]],
        [[buy_row("Week_Puzzle", "fulluser1", "weekbuyer", 20)], []],
    ]
    balances = [(0, 300, 200, 500), (80, 290, 210, 500), (50, 290, 240, 500),
                (55, 290, 235, 500), (35, 290, 235, 520)]
    purchases = [collection_row("Hollow_Knight", "buyer1"),
                 collection_row("Week_Arcade", "weekbuyer"),
                 collection_row("Week_Puzzle", "weekbuyer")]
    for day, (records, amounts, count) in enumerate(
            zip(expected_records, balances, [0, 1, 2, 2, 3], strict=True), 1):
        label = f"day_{day:02}"
        assert_day(output / label, sorted((WEEK / label).glob("*.txt")), records)
        buyer, seed_buyer, seller, full = amounts
        assert_state(output / label, {"buyer1": seed_buyer, "seller1": seller, "fulluser1": full},
                     [manager, account_row("weekbuyer", "FS", buyer)],
                     [ARCADE] if day < 4 else [ARCADE, PUZZLE], purchases[:count])

    assert "weekbuyer - FS - $80.00" in (
        output / "day_03/sessions/session_01/console.log").read_text()
    assert "weekbuyer (full-standard)" in (
        output / "day_03/sessions/session_02/console.log").read_text()
    assert [p.read_bytes() for p in SEED] == original


def test_weekly_stops_after_day_three_failure(phase6_frontend, tmp_path):
    inputs = tmp_path / "Failure sessions"
    shutil.copytree(WEEK, inputs)
    (inputs / "day_03/02_buy_arcade.txt").write_bytes(b"login\nweekbuyer\n")
    output = tmp_path / "Weekly failure"
    result = run_workflow("weekly.sh", phase6_frontend, output, inputs)
    assert result.returncode == 1
    assert result.stdout.count("Daily complete.") == 2
    assert "Weekly: day_03 failed (exit 1)" in result.stderr
    assert sorted(path.name for path in output.iterdir()) == ["day_01", "day_02", "day_03"]
    for day in ("day_01", "day_02"):
        assert all((output / day / "state" / name).is_file() for name in STATE_NAMES)
    assert not (output / "day_03/state").exists()
    assert not (output / "day_03/backend.log").exists()
    assert "weekbuyer (full-standard)" in (
        output / "day_03/sessions/session_02/console.log").read_text()
