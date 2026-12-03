# tmux · stay oriented

**F1** toggle · F2 Vim · F3 search · F4 aliases · F5 Git · F6 agents
**Session** = task · **window** = tab · **pane** = split view.
**Prefix** is usually Ctrl-b: press it, release, then the next key.
Check yours: `tmux show-options -gv prefix`. No key changes are required.

## Start, leave, return

```sh
t              # choose a session; create main when none exist
t research     # return to research, or create it
t list         # names and IDs; handy on a phone
t detach       # leave everything running; reconnect with t
t help         # command menu
```

Inside tmux, `t NAME` switches without nesting. Session names match exactly.
`t new NAME` insists on a new session; `t attach NAME` never creates one.
`tn NAME`, `ta NAME`, `td` and `tmenu` remain available.
Use `t open status` for a session named after a command.

## One small habit at a time

1. Make a named session, then detach and return. Nothing is lost.
2. Make one window per activity. Split only closely related work.
3. Zoom a pane when reading; zoom again to restore the layout.

| Do this | Keys after Prefix | Shell command |
|---|---|---|
| Move between panes | ← ↓ ↑ → | `t pane left` / `down` / `up` / `right` |
| Next pane | o | `t pane` |
| Zoom / restore | z | `t zoom` |
| Split left / right | % | `t split` |
| Split top / bottom | " | `t split down` |
| New window | c | `t window` |
| Next / previous window | n / p | `t next` / `t prev` |
| Choose a session | s | `t` |
| Detach, keep work | d | `t detach` |

New splits/windows from `t` keep the current directory. Commands run at a shell
prompt; while Vim owns the pane, use Prefix keys or return to its shell.
`Prefix 0…9` jumps to a window; `Prefix ;` returns to the previous pane.
`exit` closes a shell pane. Detach is the safe way to leave work running.

## Phone / Termius

Use `t` and `cheat tmux` when modifier keys are awkward. Use `t zoom` for a
full-screen pane. Type `q` in help to close it and return to your work.
Small screens use a temporary help window. Unknown SSH/phone profiles never
auto-open sheets. Set `CHEAT_CLIENT=phone` for explicit phone behavior.
Desktop and phone clients share layouts; separate sessions avoid competing
for the same layout. Do not change `$TERM` to pretend to be another terminal.

## Scroll, select, copy

`Prefix [` enters copy mode; `Prefix ]` pastes the tmux buffer.
Arrows move; PageUp/PageDown scroll. Check the active selection keys:

```sh
tmux show-window-options -gv mode-keys
```

- **vi:** Space starts selection; Enter copies; q leaves.
- **emacs:** Ctrl-Space starts; Alt-w copies; Escape leaves.

Tmux buffers and the OS clipboard are separate. `sk clip copy` reads stdin;
`sk clip paste` prints a supported clipboard. SSH clipboard behavior depends on
the client. Do not assume the remote server's clipboard is your phone's.

## Keep sessions light

```sh
t status          # server + pane-process CPU/memory snapshot
t prune 7         # preview empty sessions inactive for at least 7 days
t prune 7 --apply # recheck candidates, then remove eligible sessions
```

Pruning protects attached sessions, foreground/background/stopped jobs,
custom pane commands, shared windows, retained output and uncertain snapshots.
It only considers sleeping Bash/Zsh shells without other pane processes.
Recent session or window activity also protects them. There is no daemon.
Apply discards those shells' scrollback and shell state; inspect the preview.
Process snapshots cannot prove what arbitrary shell builtins are doing.
Processes detached from both a pane's process tree and TTY are outside scope.
CPU is `ps` lifetime average; shared memory can be counted more than once.

## Discover without memorizing

`Prefix ?` shows your actual bindings · `Prefix :` opens tmux's prompt.
`Prefix ,` renames a window · `Prefix $` renames a session.
`Prefix !` moves a pane into its own window.
Close sheets before `Prefix Space` cycles layouts: help is a normal pane.
Edit your guide with `cheat edit tmux` and reopen it to see the changes.
[tmux manual](https://man.openbsd.org/tmux.1)

## Should I use tmux for this?

- Will the work need to survive an SSH disconnect?
- Do I need several shells visible together?
- Will I return to this named workspace later?

## Session search, scoped server, and lifecycle

```sh
tl                 # list sessions: windows, idle time, command, path
tl studio          # search name, running command, or working directory
tmenu              # session manager: attach, create, rename, kill
ta studio          # attach / switch by name, command or directory pattern
ta                 # reattach the most recent session
tk old-branch      # kill that session; tk old-branch:3 kills one window
tfreeze big-build  # SIGSTOP the work in its panes (frees CPU, not RAM)
tthaw big-build    # SIGCONT the same processes
```
