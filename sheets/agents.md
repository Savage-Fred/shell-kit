# Agent harnesses · keep work reviewable

**F6** toggle this sheet · F1 tmux · F2 Vim · F3 search · F5 git

## Reach first

```sh
sk agents            # local process names/resources, not task progress
sk agents HOST       # same on an explicit SSH alias (no credential copying)
t status             # resource usage per tmux session, including child jobs
git status -sb       # know the checkout and any existing edits
codex               # start Codex here
claude              # start Claude Code here
gemini              # start Gemini CLI here
agy                 # start Antigravity CLI here
```

Run one harness per task in its own tmux session and Git worktree.
Read this repo's instructions before editing. Keep secrets out of prompts,
commits, logs and handoffs.

## A quick question, saved for later

```sh
sk ask codex 'Explain the Vim command ciw'
sk ask claude 'Explain git restore --staged'
sk ask agy 'What is a tmux session?'
sk tmp peek                  # last successful answer
sk tmp peek | sk clip copy   # copy it; terminal permission may be needed
sk tmp path                  # saved file path
```

Only the supplied question is passed; `-` reads it from stdin. The CLI runs in
an empty temporary working directory with its default model and existing login.
Codex is read-only, Claude has tools disabled, and agy uses plan/sandbox mode.
Provider settings/policies still apply. Answers are never executed. Each call
uses your provider allowance; no automatic polling or scheduled calls occur.

`sk agents` is a process snapshot. It cannot see cloud work or know whether an
agent is thinking, waiting or done. Generic Node/Python names may hide a CLI.
Use the provider's task UI for that; use `t status` to locate resource-heavy
sessions. Neither helper reads process arguments, conversations or pane text.

## Continue a conversation

```sh
codex resume         # choose a Codex session
claude -c            # continue Claude's most recent conversation here
gemini --resume latest
agy -c               # continue Antigravity's most recent conversation
```

Use each harness's `--help` for session selection and changed options.
Resume in the same project; check the branch and working tree again.

## A useful first request

> Read the repo instructions and current issue. Trace the affected path and
> its callers. Make the smallest fix, run the relevant check, then show the
> diff, test result and remaining risk.

Give the agent an issue or observable failure, acceptance criteria and
constraints. Ask for a checkpoint before a long run.

## Check the result

```sh
git diff --check           # whitespace errors
git diff                   # unstaged edits
git diff --staged          # exact proposed commit
git status -sb             # untracked or unrelated work
```

Read the changed code and run the repo's own check before merging. In a
shared checkout, stage exact paths; leave other work untouched.

## When a run gets messy

- Ask for current branch, changed paths, completed checks and next step.
- Make a short handoff with issue link, commit, test result and blocker.
- Start a fresh session for a new task; resume only the same task.
- Use `cheat git` for worktrees, diffs and recovery commands.
