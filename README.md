# session-hijacker

`session-hijacker` creates encrypted local checkpoint bundles so one coding
agent can hand work to another without copying raw credentials or relying on a
live terminal process.

The first supported handoff path is Codex and Hermes on one local user account.
The tool captures a redacted digest of the source session, the current git
worktree state, verification notes, and a target-agent resume prompt.
