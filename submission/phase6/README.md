# Phase 6 source and reproduction guide

CSCI 3060U, Fall 2026 · Digital Games Distribution System · Sabre Inc.

Follow the [extraction and run instructions](../../docs/Run_Instructions.md) to create a fresh folder outside the original checkout and run the commands
from its root. On Windows, use Ubuntu WSL in the VS Code integrated terminal.
The guide also covers MSYS2 UCRT64. It includes the standalone programs,
both regression suites and the Daily and Weekly demonstrations.

- [Integration report and user guide](Phase6_Integration_Report_and_User_Guide.pdf)
- [Daily outputs](../../docs/Phase6_Daily.md)
- [Weekly outputs](../../docs/Phase6_Weekly.md)
- [Evidence and provenance](evidence/README.md)

Check the 19 preserved evidence files from the extracted ZIP root:

```bash
(cd submission/phase6/evidence && sha256sum -c SHA256SUMS)
```

On December 7, 2026, a team member independently tested the project in
Ubuntu WSL through the VS Code integrated terminal. C++17 compilation
succeeded. The Front End passed 17/17 cases and pytest passed 211/211 cases
in 4.02 seconds, for 228/228 overall. Daily completed successfully and
Weekly completed all five days, producing 15/15 state files and 5/5 merged
transaction files. On Day 5, `weekbuyer` had $35.00 and owned
`Week_Arcade` and `Week_Puzzle`.

See the [integration defect report](../../docs/Phase6_Integration_Defect_Report.md)
for the earlier automated results and open client decisions.

## Second independent verification

A second independent manual run used a fresh ZIP extraction outside the
original repository. C++17 compilation and both standalone programs succeeded.
The Back End created `daymanager` as AM with $0.00. The Front End passed
17/17 and pytest passed 211/211 in 2.73 seconds with zero skips, for 228/228
overall. Daily and all five Weekly days completed, producing all 15 Weekly
state files and five merges. The final `weekbuyer` balance was $35.00, with
`Week_Arcade` and `Week_Puzzle` owned. All 19 packaged evidence checksums passed.
The Python 3.14.4 pip recovery in the run instructions was needed for this run.
