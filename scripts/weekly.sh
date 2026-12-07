#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
shopt -s nullglob

if (( $# != 7 )); then
    printf 'Usage: bash %s <frontend> <python> <accounts> <games> <collection> <new-output-directory> <session-root>\n' "$0" >&2
    exit 2
fi

frontend=$1
python=$2
accounts=$3
games=$4
collection=$5
output=$6
session_root=$7
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

if [[ ! -d "$session_root" ]]; then
    printf 'Weekly: session root is not a directory: %s\n' "$session_root" >&2
    exit 1
fi
if ! mkdir -- "$output"; then
    printf 'Weekly: cannot create a fresh output directory: %s\n' "$output" >&2
    exit 1
fi

for number in {1..5}; do
    printf -v day 'day_%02d' "$number"
    day_output=$output/$day
    sessions=("$session_root/$day/"*.txt)
    if (( ${#sessions[@]} < 2 )); then
        printf 'Weekly: %s needs at least two .txt session inputs in %s/%s\n' "$day" "$session_root" "$day" >&2
        exit 1
    fi

    printf 'Weekly: starting %s\n' "$day"
    if "$BASH" "$script_dir/daily.sh" "$frontend" "$python" "$accounts" "$games" \
        "$collection" "$day_output" "${sessions[@]}"; then
        accounts=$day_output/state/current_user_accounts.txt
        games=$day_output/state/available_games.txt
        collection=$day_output/state/game_collection.txt
    else
        status=$?
        printf 'Weekly: %s failed (exit %d). Check Daily diagnostics in %s.\n' "$day" "$status" "$day_output" >&2
        exit "$status"
    fi
done

printf 'Weekly complete. Five state snapshots: %s\n' "$output"
