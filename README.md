# session-hijacker

`session-hijacker` creates encrypted local checkpoint bundles so one coding
agent can hand work to another without copying raw credentials or relying on a
live terminal process.

The first supported handoff path is Codex and Hermes on one local user account.
The tool captures a redacted digest of the source session, the current git
worktree state, verification notes, and a target-agent resume prompt.

## Onboarding

Install from a local checkout:

```bash
cd /home/yoonhyeon/projects/session-hijacker
uv tool install --force /home/yoonhyeon/projects/session-hijacker
session-hijacker doctor
```

Or install directly from GitHub:

```bash
uv tool install --force git+https://github.com/snvnn/session-hijacker.git
session-hijacker doctor
```

`doctor` should report that both local agent homes are visible:

```text
codex_home=/home/yoonhyeon/.codex exists=True
hermes_home=/home/yoonhyeon/.hermes exists=True
```

Default local state:

```text
bundles: ~/.local/share/session-hijacker
key:     ~/.config/session-hijacker/key
```

The key file is created on first encrypted bundle write. Keep it private; losing
it means existing encrypted bundles cannot be decrypted.

## Capture From Codex To Hermes

Run this from the project workspace whose state should be handed off:

```bash
session-hijacker capture --from codex --target hermes --workspace "$PWD"
session-hijacker list
session-hijacker resume <bundle_id> --to hermes
```

The `resume` command prints a safe prompt. Paste that prompt into a new Hermes
turn if you only want prompt-based handoff.

To create a Hermes session file instead:

```bash
session-hijacker resume <bundle_id> --to hermes --mode hermes-import
```

Then run the printed command inside Hermes:

```text
/resume handoff_<bundle_id>
```

## Capture From Hermes To Codex

If you know the Hermes session id:

```bash
session-hijacker capture \
  --from hermes \
  --target codex \
  --workspace "$PWD" \
  --session <hermes_session_id>

session-hijacker list
session-hijacker resume <bundle_id> --to codex
```

Codex handoff is prompt-based in the current version. The tool does not write
directly into Codex internal session files.

## Useful Checks

```bash
session-hijacker --help
session-hijacker capture --help
session-hijacker resume --help
```

Development verification:

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run basedpyright
```
