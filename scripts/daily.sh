#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C

fail() {
    printf 'Daily: %s\n' "$*" >&2
    exit 1
}

if (( $# < 7 )); then
    printf 'Usage: bash %s <frontend> <python> <accounts> <games> <collection> <new-output-directory> <session-input> [...]\n' "$0" >&2
    exit 2
fi

frontend=$(type -P -- "$1") || fail "Front End executable not found: $1"
python=$(type -P -- "$2") || fail "Python interpreter not found: $2"
accounts=$3
games=$4
collection=$5
output=$6
shift 6

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
backend=$script_dir/../back_end/main.py
for input in "$backend" "$accounts" "$games" "$collection" "$@"; do
    [[ -f "$input" && -r "$input" ]] || fail "input file is missing or unreadable: $input"
done
for input in "$@"; do
    [[ -s "$input" ]] || fail "session input is empty: $input"
done

# Pass absolute Windows paths to native programs under MSYS2.
program_path() {
    case $OSTYPE in
        msys*|cygwin*) cygpath -am -- "$1" ;;
        *) printf '%s\n' "$1" ;;
    esac
}

if [[ -e "$output" || -L "$output" ]]; then
    fail "output directory already exists: $output"
fi
mkdir -- "$output" || fail "cannot create output directory: $output"
printf 'Daily diagnostics: %s\n' "$output" >&2
mkdir -- "$output/sessions" "$output/state.pending"

accounts_arg=$(program_path "$accounts")
games_arg=$(program_path "$games")
collection_arg=$(program_path "$collection")
session_end=$(printf '00%20s000000000' '')
merged=$output/merged_daily_transactions.txt
: > "$merged"

validate_session() {
    # Validate record codes, widths, and exactly one enclosing logout.
    awk -v marker="$session_end" '
        {
            sub(/\r$/, "")
            code = substr($0, 1, 2)
            length_expected = code ~ /^0[0126]$/ ? 31 :
                (code == "03" ? 51 : (code == "04" ? 67 : (code == "05" ? 44 : 0)))
            if (ended || length($0) != length_expected || length_expected == 0 ||
                substr($0, 3, 1) != " ") exit 1
            if (code == "00") {
                if ($0 != marker) exit 1
                ended = 1
            }
        }
        END { if (!ended) exit 1 }
    ' "$1"
}

session_number=0
for input in "$@"; do
    session_number=$((session_number + 1))
    printf -v label 'session_%02d' "$session_number"
    session_dir=$output/sessions/$label
    mkdir -- "$session_dir"
    cp -- "$input" "$session_dir/input.txt"
    # Preserve the original bytes above and normalize the stream for getline.
    sed 's/\r$//' -- "$session_dir/input.txt" > "$session_dir/stdin.txt"
    transactions=$session_dir/transactions.txt
    console=$session_dir/console.log
    transactions_arg=$(program_path "$transactions")
    if "$frontend" "$accounts_arg" "$games_arg" "$collection_arg" "$transactions_arg" \
        < "$session_dir/stdin.txt" > "$console" 2>&1; then
        :
    else
        status=$?
        fail "$label Front End exited $status. See $console"
    fi
    if grep -q '^Error:' -- "$console"; then
        fail "$label reported a Front End error. See $console"
    fi
    last_message=$(tail -n 1 -- "$console")
    if [[ "${last_message%$'\r'}" != 'Logged out. Daily transaction file written.' ]] ||
        ! validate_session "$transactions"; then
        fail "$label did not complete exactly one session. See $console and $transactions"
    fi
    # Emit LF and retain the fixed-width spaces in every record.
    awk '{ sub(/\r$/, ""); print }' "$transactions" >> "$merged"
done
printf '%s\n' "$session_end" >> "$merged"

pending=$output/state.pending
new_accounts=$pending/current_user_accounts.txt
new_games=$pending/available_games.txt
new_collection=$pending/game_collection.txt
backend_log=$output/backend.log
backend_arg=$(program_path "$backend")
merged_arg=$(program_path "$merged")
new_accounts_arg=$(program_path "$new_accounts")
new_games_arg=$(program_path "$new_games")
new_collection_arg=$(program_path "$new_collection")
status=0
"$python" -B "$backend_arg" "$accounts_arg" "$games_arg" "$collection_arg" \
    "$merged_arg" "$new_accounts_arg" "$new_games_arg" "$new_collection_arg" \
    > "$backend_log" 2>&1 || status=$?
cat -- "$backend_log" >&2
(( status == 0 )) || fail "Back End exited $status. See $backend_log"
if grep -q '^ERROR:' -- "$backend_log"; then
    fail "Back End reported an error. See $backend_log"
fi

validate_state() {
    local path=$1 kind=$2 width=$3 terminator=$4
    [[ -f "$path" && -s "$path" ]] && awk -v kind="$kind" -v width="$width" -v marker="$terminator" '
        {
            sub(/\r$/, "")
            if (ended || length($0) != width) exit 1
            if ($0 == marker) {
                ended = 1
                next
            }
            if (kind == "accounts") {
                name = substr($0, 1, 15)
                type = substr($0, 16, 4)
                balance = substr($0, 20, 9)
                if (name !~ /[^ ]/ || name ~ /^ *END *$/ ||
                    type !~ /^ (AA|AM|FS|BS|SS) $/ ||
                    balance !~ /^[0-9]{6}\.[0-9]{2}$/) exit 1
            } else {
                title = substr($0, 1, 25)
                user = substr($0, 27, 15)
                if (title !~ /[^ ]/ || title ~ /^ *END *$/ ||
                    substr($0, 26, 1) != " " || user !~ /[^ ]/) exit 1
                if (kind == "games" && substr($0, 42) !~ /^ [0-9]{3}\.[0-9]{2}$/) exit 1
            }
        }
        END { if (!ended) exit 1 }
    ' "$path"
}

validate_state "$new_accounts" accounts 28 "$(printf '%-28s' END)" ||
    fail "invalid Back End output: $new_accounts"
validate_state "$new_games" games 48 "$(printf '%-42s000000' END)" ||
    fail "invalid Back End output: $new_games"
validate_state "$new_collection" collection 41 "$(printf '%-41s' END)" ||
    fail "invalid Back End output: $new_collection"

# Publish all three files together only after the run is validated.
mv -- "$pending" "$output/state"
printf 'Daily complete. Updated state: %s/state\n' "$output"
