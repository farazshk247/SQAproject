# Phase 6 run instructions

## Set up Ubuntu WSL in VS Code

On Windows, open the project folder in VS Code and select <strong>Terminal → New Terminal</strong>. If Ubuntu is already installed, enter it from PowerShell:

```powershell
wsl -d Ubuntu
```

For first-time setup, run `wsl --install -d Ubuntu` in an administrator
PowerShell, complete Ubuntu's first launch, then return to the VS Code terminal.

Run the remaining commands in Ubuntu Bash.

```bash
sudo apt update
sudo apt install -y git g++ python3 python3-venv unzip
```

## Extract the submission ZIP

Replace the example ZIP path with its actual location. Windows drives appear
under `/mnt`. The commands create a unique folder in your Linux home directory,
outside the original Windows checkout. Keep the quotes for paths with spaces.

```bash
zip_path="/mnt/c/path/to/Phase6_Source_and_Evidence.zip"
extract_dir=$(mktemp -d "$HOME/phase6-extracted.XXXXXX")
unzip -n "$zip_path" -d "$extract_dir"
cd "$extract_dir"
ls front_end back_end scripts test_cases
```

## Create the Python environment

```bash
mkdir -p "$HOME/.venvs"
env_dir=$(mktemp -d "$HOME/.venvs/sqa-phase6.XXXXXX")
python3 -m venv "$env_dir"
source "$env_dir/bin/activate"
python -m pip install pytest==9.2.0
front=build/frontend
py="$VIRTUAL_ENV/bin/python"
```

These Ubuntu dependency and environment commands also apply to native Ubuntu.
The Back End uses the Python standard library. The test suite requires pytest
and Python 3.11 or later. Keep the same Bash terminal for the steps below.

## MSYS2 UCRT64 on Windows

Open an MSYS2 **UCRT64** Bash terminal and change to the project folder
using a path such as `cd "/c/path/to/Phase 6"`. Install the UCRT64 compiler
with `pacman -S --needed mingw-w64-ucrt-x86_64-gcc`. Use an installed native
Windows Python 3.11 or later. If needed, set `win_python` to its absolute
forward-slash path, such as `/c/path/to/python.exe`. Keep UCRT64 and MSYS2 core
utilities on PATH.

```bash
win_python=python
"$win_python" -m venv .venv-ucrt64
source .venv-ucrt64/Scripts/activate
py="$PWD/.venv-ucrt64/Scripts/python.exe"
"$py" -m pip install pytest==9.2.0
front=build/frontend.exe
```

## Compile and run each program

```bash
mkdir -p build results
g++ -std=c++17 -Wall -Wextra front_end/*.cpp -o "$front"

seed=(test_cases/common/current_user_accounts.txt
      test_cases/common/available_games.txt
      test_cases/common/game_collection.txt)
demo=test_cases/phase6/daily_demo
standalone=$(mktemp -d results/standalone.XXXXXX)

"$front" "${seed[@]}" "$standalone/session.txt" < "$demo/01_create_manager.txt"
"$py" back_end/main.py "${seed[@]}" "$standalone/session.txt" \
  "$standalone/current_user_accounts.txt" "$standalone/available_games.txt" \
  "$standalone/game_collection.txt"
cat "$standalone/session.txt"
grep '^daymanager ' "$standalone/current_user_accounts.txt"
```

To use the Front End interactively, omit the input redirection and enter one
command or argument per line. Start with `login` and a username, then finish
with `logout`. The Back End takes the three starting files, the Front End
transaction file and three output paths in accounts, games and collection order.

## Run both regression suites

```bash
bash scripts/run_tests.sh -v "$PWD/$front"
export PHASE6_FRONTEND="$PWD/$front"
export PHASE6_BASH="$(command -v bash)"
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
"$py" -m pytest -q
```

Expect 17 Front End passes and 211 pytest passes with zero skips.
`PHASE6_FRONTEND` enables the integration tests. `PHASE6_BASH` selects the
Bash used by the workflow tests. In UCRT64, use its absolute Windows path
with `export PHASE6_BASH="$(cygpath -m "$(command -v bash)")"`. Disabling
plugin autoload keeps unrelated installed pytest plugins out of the run.
The Front End harness stores results under `results/run_*/`.

## Run the Daily and Weekly demonstrations

```bash
run=$(mktemp -d 'results/phase6 demo.XXXXXX')
bash scripts/daily.sh "$front" "$py" "${seed[@]}" "$run/Daily" \
  "$demo/01_create_manager.txt" "$demo/02_list_game.txt" "$demo/03_buy_existing_game.txt"
bash scripts/weekly.sh "$front" "$py" "${seed[@]}" "$run/Weekly" \
  test_cases/phase6/weekly_demo

cat "$run/Daily/merged_daily_transactions.txt"
ls "$run/Daily/state"
find "$run/Weekly" -type f -path '*/state/*.txt' | sort
find "$run/Weekly" -type f -name merged_daily_transactions.txt | sort
grep '^weekbuyer ' "$run/Weekly/day_05/state/current_user_accounts.txt"
grep ' weekbuyer *$' "$run/Weekly/day_05/state/game_collection.txt"
```

Repeat the `mktemp` command for every new run. Leave the `Daily` and
`Weekly` child paths for their scripts to create. Expect 15 Weekly state
files, five merges and a final `weekbuyer` balance of $35.00 with
`Week_Arcade` and `Week_Puzzle`. See the [Daily](Phase6_Daily.md) and
[Weekly](Phase6_Weekly.md) guides for logs and failure handling.

## Troubleshooting from the December 7, 2026 independent run

### Windows executable permission denied

The Windows build compiled successfully, but the laptop blocked it from
launching. All 17 initial regression cases failed at launch. The exact Windows
security policy was not established. Use Ubuntu WSL and rebuild the Linux Front
End there. That build ran all 17 cases successfully.

### CRLF in scripts and regression inputs

Bash initially failed to parse CRLF scripts in WSL. After the scripts were
normalized, CRLF in the regression inputs caused the Front End to reject
commands. Normalizing the inputs resolved those failures.

The repository's `.gitattributes` enforces LF for the three runnable scripts,
all test-case text fixtures and the evidence checksum manifest. Evidence
`.txt` files are marked `-text` so Git preserves their bytes. The manually
tested checkout uses `core.autocrlf=input`. Check a Git checkout with:

```bash
git config --get core.autocrlf
git ls-files --eol -- scripts/daily.sh scripts/weekly.sh scripts/run_tests.sh \
  'test_cases/test_*/input.txt'
```

If an older checkout or extraction contains CRLF, the following repair changes
only CRLF pairs in the three scripts and 17 original session inputs. It leaves
fixed-width spaces, expected outputs and submission evidence alone.

```bash
python3 - <<'PY'
from pathlib import Path

paths = [Path("scripts") / name for name in ("daily.sh", "weekly.sh", "run_tests.sh")]
paths.extend(Path("test_cases").glob("test_*/input.txt"))
for path in paths:
    original = path.read_bytes()
    normalized = original.replace(b"\r\n", b"\n")
    if normalized != original:
        path.write_bytes(normalized)
PY
```

### Missing virtual environment support

Ubuntu initially lacked `python3.14-venv`. Install `python3-venv` for
Ubuntu's default interpreter, or the version-specific package matching the
interpreter you use. Check the version with `python3 --version`. For Python
3.14, run `sudo apt install python3.14-venv`. Create and activate a fresh
environment using a new directory name if the first creation left a partial one:

```bash
env_dir=$(mktemp -d "$HOME/.venvs/sqa-phase6.XXXXXX")
python3 -m venv "$env_dir"
source "$env_dir/bin/activate"
python -m pip install pytest==9.2.0
py="$VIRTUAL_ENV/bin/python"
```

### Python bytecode error

Pip and pytest encountered `ValueError: bad marshal data (invalid reference)`
in the first independent run. The error recurred during pip installation in
a completely fresh Python 3.14.4 virtual environment on the second run.
The root cause remains unconfirmed.

If pip reports this error, keep the project virtual environment active and
confirm `VIRTUAL_ENV` points to it before clearing its cached bytecode. These
commands recovered the second run:

```bash
find "$VIRTUAL_ENV" -type f -name '*.pyc' -delete
export PYTHONDONTWRITEBYTECODE=1
python -B -m pip install --no-cache-dir pytest==9.2.0
python -B -m pytest --version
```

Continue with the normal regression command in the same terminal. It passed
all 211 tests after this recovery. The export applies to the current shell.
An unaffected environment can use the regular setup above.

If pytest itself reports the error, the first run also benefited from a fresh
environment and clearing project bytecode:

```bash
find back_end tests -type f -name '*.pyc' -delete
```

With the regression variables set, this optional diagnostic command was used
in the first run:

```bash
export PYTHONDONTWRITEBYTECODE=1
python -B -m pytest -p no:cacheprovider --assert=plain -q
unset PYTHONDONTWRITEBYTECODE
```
