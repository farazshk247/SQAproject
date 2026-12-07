# Verified Phase 6 submission evidence

All 19 text files here were copied byte for byte from the named successful
Ubuntu WSL demonstrations in the verified Stage 4 run at
`results/run_phase6_stage4_20261206/`. The [SHA-256 manifest](SHA256SUMS)
records the copied files. From this evidence directory, run
`sha256sum -c SHA256SUMS` in Bash to verify them.

| Evidence | Source in the Stage 4 results |
| --- | --- |
| `daily/sessions/session_01/input.txt` through `session_03/input.txt` | `Daily WSL/sessions/session_NN/input.txt`, in numerical order |
| `daily/merged_daily_transactions.txt` | `Daily WSL/merged_daily_transactions.txt` from that same run |
| `weekly/day_01/state/` through `weekly/day_05/state/` | The three files in each matching `Weekly WSL/day_NN/state/` |

The Daily demonstration creates `daymanager`, lists `Daily_Arcade`, then
buys the seed listing `Hollow_Knight`. The merged file contains codes
`01, 00, 03, 00, 04, 00, 00`. The final `00` is the required extra
empty-session record.

The Weekly inputs are in `test_cases/phase6/weekly_demo/`. From the ZIP root,
follow the [reproduction guide](../README.md) to run both demonstrations.
Compare Weekly state records day by day and compare the Daily merge to
`daily/merged_daily_transactions.txt`. The supplied evidence preserves
the original WSL bytes. When comparing a Windows run, ignore only LF versus
CRLF and retain all fixed-width field padding.
