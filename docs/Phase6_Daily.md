# Phase 6 Daily run

Follow the [run instructions](Run_Instructions.md) to build the Front End and
run the Daily demonstration with a fresh output path.

From Bash, invoke the script with the Front End executable, Python 3 interpreter,
three starting state files, a new output directory, and one or more session
inputs in replay order.

```text
bash scripts/daily.sh <frontend> <python> <accounts> <games> <collection> <new-output-directory> <session-input> [...]
```

Use Bash paths, quoting each path that contains spaces. The output directory's
parent must already exist. Each input contains one login/logout session. The
script preserves the original input bytes in `sessions/session_NN/input.txt`
and supplies an LF-normalized copy from `stdin.txt` to the Front End. Each
session directory also holds the original transaction file and console log.
The merged file uses LF and ends with an extra empty-session record.

Exit 0 and the `state/` directory indicate a completed run. Check the session
console logs and `backend.log` if a run fails. Any files left under
`state.pending/` are diagnostic output from an incomplete run. Use a new
output directory for a retry.

## Stage 2 assumptions and open questions

- All Front End processes start from the same three files. The demonstration
  uses independent sessions so no session needs to see a listing or account
  created by another process that day. Confirm same-day visibility and
  conflict-handling expectations with the client.
- Daily treats a Front End command error or a Back End transaction rejection
  as a failed run even if the program exits 0. Back End diagnostics are
  retained and displayed. Confirm whether rejected transactions should be
  allowed in a completed day for the submission demonstration.
- State validation follows the current readers and writers, including
  48-character available-game rows, 41-character collection rows, and the
  zero-filled price field on the games terminator. The widths assume
  single-byte text. Confirm the required format if the client supplies
  different widths or terminator rules.
- The demonstration exercises the existing `AM` type. The tracked repository
  does not establish that the client selected that option.
