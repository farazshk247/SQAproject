"""Helpers for running the real Phase 6 executables from pytest."""

import os
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
STATE_NAMES = ("current_user_accounts.txt", "available_games.txt", "game_collection.txt")
SEED = tuple(ROOT / "test_cases" / "common" / name for name in STATE_NAMES)
SESSION_END = "00" + " " * 20 + "000000000"


@pytest.fixture(scope="session")
def phase6_frontend():
    configured = os.environ.get("PHASE6_FRONTEND")
    if not configured:
        pytest.skip("set PHASE6_FRONTEND to a compiled Front End to run live integration tests")
    executable = Path(configured).resolve()
    assert executable.is_file(), f"missing Front End: {executable}"
    return executable


def run_program(*args, stdin=None):
    command = [arg.as_posix() if isinstance(arg, Path) else arg for arg in args]
    return subprocess.run(command, cwd=ROOT, input=stdin, text=True, encoding="utf-8",
                          capture_output=True, timeout=60)


def run_workflow(script, frontend, output, *inputs):
    bash = os.environ.get("PHASE6_BASH", "bash")
    return run_program(bash, ROOT / "scripts" / script, frontend, Path(sys.executable),
                       *SEED, output, *inputs)


def account_row(name, kind, balance):
    return f"{name:15} {kind} {balance:09.2f}"


def game_row(title, seller, price):
    return f"{title:25} {seller:15} {price:06.2f}"


def collection_row(title, owner):
    return f"{title:25} {owner:15}"


def buy_row(title, seller, buyer, price):
    return f"04 {title:25} {seller:15} {buyer:15} {price:06.2f}"
