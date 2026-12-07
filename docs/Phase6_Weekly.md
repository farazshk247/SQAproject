# Phase 6 Weekly run

```text
bash scripts/weekly.sh <frontend> <python> <accounts> <games> <collection> <new-output-directory> <session-root>
```

Run from the repository root with Bash. Quote paths containing spaces. The
output directory must be fresh and its parent must exist. The session root
contains `day_01` through `day_05`. Each day needs at least two `*.txt` files
with one login/logout session apiece. Within each day, files run in filename
order under the C locale. Use numbered prefixes to specify the order.

Follow the [run instructions](Run_Instructions.md) for the Ubuntu WSL and
MSYS2 setup, the five-day command and the checks for 15 state files and
five merges. Each invocation uses a fresh output path.

## Demonstration

| Day | First session | Second session |
| --- | --- | --- |
| 1 | `admin1` creates `weekmanager` (AM) and `weekbuyer` (FS). | `seller1` lists `Week_Arcade` at $30.00. |
| 2 | `weekmanager` logs in and adds $80.00 to `weekbuyer`. | `buyer1` buys the seed listing `Hollow_Knight` from `seller1` for $10.00. |
| 3 | `weekmanager` lists accounts and sees the carried $80.00 balance. | `weekbuyer` logs in and buys `Week_Arcade` for $30.00. |
| 4 | `weekmanager` refunds $5.00 to `weekbuyer` from `seller1`. | `fulluser1` lists `Week_Puzzle` at $20.00. |
| 5 | `weekbuyer` buys `Week_Puzzle` from `fulluser1` for $20.00. | `weekmanager` lists accounts and finds the carried `Week_Puzzle` listing. This session sees the $55.00 opening balance. The end-of-day balance is $35.00. |

Weekly invokes Daily once per day. See [Daily run](Phase6_Daily.md) for its
session logs, merge format and validation. All sessions within a day use
that day's starting snapshot, so the demonstration uses cross-day dependencies.
The current Back End retains listings and ownership on refunds and retains
listings after purchases. The scripts preserve that behavior. See the [integration defect report](Phase6_Integration_Defect_Report.md) for the duplicate purchase fix and open client decisions.

## Evidence and failure handling

Each successful day retains three files in `day_NN/state/`, the merge in
`day_NN/merged_daily_transactions.txt`, Back End diagnostics in
`day_NN/backend.log`, and session inputs, transaction files and console logs
under `day_NN/sessions/`. If a day fails, Weekly returns its failure status
and stops before starting the next day. Earlier successful snapshots remain
available. A failed day's `state.pending/` is diagnostic output.

The submission evidence preserves all 15 state files from the automated
Stage 4 WSL Weekly run. The separate Daily evidence preserves three session
inputs and their merge. See the [evidence manifest](../submission/phase6/evidence/README.md).
The December 7 independent WSL run reproduced all five days, all 15 state
files and five merges. Day 5 ended with $35.00 and both demonstration games
owned by `weekbuyer`.