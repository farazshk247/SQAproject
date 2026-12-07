# Phase 6 Integration Defect Report

Draft for team review · CSCI 3060U · Digital Games Distribution System

## Confirmed defects

| ID | How we reproduced it | Expected and pre-fix behavior | Resolution and verification |
| --- | --- | --- | --- |
| PH6-01 | Merge two sessions in which `buyer1` buys `Hollow_Knight` from the same starting snapshot. Also replay a purchase of a title already present in the starting collection. | A buyer may own one copy of a title. The Back End debited the buyer, credited the seller and appended ownership for every purchase record. | Check the current collection before transferring funds. The live Daily test verifies one ownership entry, one $10.00 debit and one $10.00 credit. Replay tests also verify that two distinct buyers can buy the same listing and that replay continues after a rejected duplicate. |
| PH6-02 | Put an admin session that deletes `arkadmin` before a session in which `arkadmin` lists a game using the same starting files. | Deleting an account cancels its inventory. The Back End accepted the later sale and created a listing with no seller account. | Reject a sale from a seller who is absent when the record is applied. The live test verifies no orphan listing and retains the rejection diagnostic. |
| PH6-03 | Delete a seller and recreate that username in an earlier session. Apply a later purchase for the now-cancelled listing, or replace the listing with another seller or price before replaying the purchase. | A purchase requires an available title and must transfer the listing price to its seller. The Back End trusted the recorded seller and amount without checking the current listing. | Check the current listing, its seller and its price before transferring funds. Live tests cover cancellation and replacement by a different seller. A replay test isolates the changed-price case. All verify that the rejected purchase leaves balances and ownership unchanged. |

PH6-01 through PH6-03 follow the purchase and deletion constraints in the
original *Extreme Project – Games Distribution (2026)* specification,
pp. 5–6, and the ordered Back End replay requirement, p. 12.
The Back End still reports a rejected record and continues replaying. Daily
retains the diagnostics and keeps that run's outputs in `state.pending/`.

## Earlier automated verification

The replay tests produced six failures and one pass before the fix. The
passing control allowed two different buyers to buy the same title.
All seven replay tests passed after the fix.

| Check | MSYS2 / Windows | Ubuntu WSL |
| --- | ---: | ---: |
| Existing Front End regression harness | 17 passed | 17 passed |
| Full pytest suite | 211 passed | 211 passed |
| Live Daily and Weekly demonstrations | Passed | Passed |

The pytest suite includes 181 existing cases, seven replay tests, 14 live
Account Manager tests and nine live workflow tests. The Account Manager tests
cover creation and reload, allowed operations, denied operations, and search
visibility. The workflow tests check exact merged records, original session
input copies, unchanged seed files, and all 15 Weekly state outputs. They
also check missing input, missing logout, market conflicts, and a Day 3
failure that prevents Days 4 and 5 from starting.

Logs, JUnit XML, the pre-fix failure transcript, and generated outputs are
preserved in `results/run_phase6_stage4_20261206/`. The WSL Front End
harness ran from an LF archive snapshot. A CRLF snapshot failed in Bash
before any tests ran.

## December 7 independent verification

On December 7, 2026, a team member independently tested the project in
Ubuntu WSL through the VS Code integrated terminal. C++17 compilation
succeeded. The Front End passed 17/17 cases and pytest passed 211/211 cases
in 4.02 seconds, for 228/228 overall. Daily completed successfully and
Weekly completed all five days, producing 15/15 state files and 5/5 merged
transaction files. On Day 5, `weekbuyer` had $35.00 and owned
`Week_Arcade` and `Week_Puzzle`.

The manual run encountered a blocked Windows executable, CRLF scripts and
inputs, missing Ubuntu virtual environment support, and a Python bytecode
error. See the [run instructions](Run_Instructions.md) for the fixes,
diagnostic commands and complete regression procedure.

## Second independent verification

A second independent manual run used a fresh ZIP extraction outside the
original repository. C++17 compilation and both standalone programs succeeded.
The Back End created `daymanager` as AM with $0.00. The Front End passed
17/17 and pytest passed 211/211 in 2.73 seconds with zero skips, for 228/228
overall. Daily and all five Weekly days completed, producing all 15 Weekly
state files and five merges. The final `weekbuyer` balance was $35.00, with
`Week_Arcade` and `Week_Puzzle` owned. All 19 packaged evidence checksums passed.
The Python 3.14.4 pip recovery in the run instructions was needed for this run.

## Outstanding requirements and assumptions

- **Client-selected Front End.** The repository implements AM and the tests
  describe its current privileges. Confirm that this is the option selected by
  the client.
- **Same-day visibility.** Separate Front End processes start with the same
  state. Confirm whether a listing from one process must become visible to a
  different process that day. The demonstrations use cross-day dependencies.
- **Rejected transactions.** The Back End continues replay after a rejection.
  Daily currently treats the rejection as a failed day, which stops Weekly.
  Confirm whether a demonstration day with rejected transactions should still
  advance.
- **Money rules.** In a live probe, three $0.004 additions displayed $300.01
  in the Front End but persisted $300.00 after record serialization. In a
  second probe the Front End accepted $1.00 for a $999,999.99 account. The Back
  End reported the file-limit rejection and preserved the balance. Confirm
  how to handle fractional cents and whether to apply the saved-balance limit
  in the Front End. The probe inputs and logs are preserved under
  `fractional-cents/` and `balance-limit/` in the Stage 4 results.
- **File formats and identifier reuse.** The Weekly run uses the current 48-character
  available-game and 41-character collection layouts and the existing games
  terminator. Confirm any different client-mandated widths or terminators.
  Current records identify accounts by username and listings by title, seller,
  and price. An identical replacement has no separate identity in those files.
