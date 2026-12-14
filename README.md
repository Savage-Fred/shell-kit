<img src="assets/sheila.svg" alt="Sheila the koala" width="120">

# Sheila's shell-kit

A saved home for small, reusable terminal tools. Sheila keeps the shortcuts
beside your work so you can stop looking them up.

Start with `bash install.sh`. Choose only the components you want. New installs
default to vanilla mode: Bash and standard Unix tools, without Python or a package
manager. Enhanced rendering and automatic sidebars are optional.

## Start here

Type `sk menu` for a numbered menu, or just `sk` for the command list. It works
with plain typing in Bash/Zsh, including an iPhone keyboard. Start with:

```sh
t project                  # attach or create; switches inside tmux
t                          # find sessions with tmux's native chooser
sk help vim                # open help; q closes it
sk learn                   # disposable Vim practice buffer
sk find clipboard          # search guides, including personal edits
t status                   # see what your tmux sessions are using
```

`t` keeps the native tmux session/window/pane model visible. Existing `t`, `tn`,
`ta` and `td` definitions take precedence; `sk tmux` is the unambiguous entry.
No prompt-time process scanning or background monitor is installed.

| Shortcut | Reference |
|---|---|
| **F1** | tmux |
| **F2** | Vim |
| **F3** | grep / ripgrep |
| **F4** | aliases and functions |
| **F5** | git |
| **F6** | agent harnesses |

Press the same key to close. On a Mac, you may need **Fn + F1…F6**; the
terminal must send function keys instead of consuming them as app shortcuts.
The command equivalents always work: `cheat tmux`, `cheat vim`, `cheat grep`,
`cheat aliases`, `cheat git`, `cheat agents`. Inside the editor,
`:call ShellKitSheet('vim', 0)` is available.

In **enhanced mode**, tmux sheets stack on the **left**, work stays on the **right**, and opening
help keeps your typing focus. Move into help with `Ctrl-b ←`; use arrows,
PageUp/PageDown, `/` to search, `g` for the top, and `q` to close. The pager
starts at the top every time and renders Markdown and highlights fenced code with Rich. It follows tmux’s
light/dark client theme; set `CHEAT_THEME=light` or `dark` to override.
Links remain visible and can be opened using your terminal's link gesture.
The three-question tmux checklist is at the end of its sheet.

Standalone Vim/Neovim uses read-only Markdown splits with syntax highlighting,
keeps focus in the edited file, and closes its help when the last work window
quits. Vim inside tmux uses the shared left column. Its automatically opened
sheet closes when that Vim process exits; manually opened sheets stay open.
Closing the last work pane also removes the remaining help panes.

### Screen and client policy

This automatic policy applies to enhanced mode. Vanilla mode opens help only on
request: a tmux popup, a standalone pager, or an editor split/tab. With no `less`,
plain references print using `cat`; use `cheat NAME` when your terminal cannot
retain the printed output after a function-key widget returns.

| Situation | Automatic behavior | Manual help |
|---|---|---|
| Local desktop / Mac | tmux on attach, Vim on editor start | Left column |
| Known `macbook` remote profile | Same | Left column |
| `phone` or unidentified SSH client | Off | Available |
| Under 120 columns or 24 rows in tmux | Off | Temporary tmux window |
| Narrow standalone Vim | Off | Temporary help tab |
| Shell outside tmux | Off | Full-screen pager |

The column uses up to 80 characters, or 40% of window width. Rendered text
is capped at 80 columns. The pager wraps when narrowed; reopen a sheet after
widening it to reflow its text for the new width. Multiple sheets
split the existing help column; work-pane splits stay intact. If another sheet
would be too short to read, manual help uses a temporary tmux window instead.

**Recommendation:** keep one tmux session per task; use windows for different
activities and work-pane splits for closely related commands. Avoid cycling
whole-window layouts (`Ctrl-b Space`) while sidebars are open: tmux treats help
as ordinary panes and can rearrange them. Close the sheets, change the layout,
then reopen. No background layout daemon fights your choices.

Tmux layouts are shared, not private per attached client. The most recently
attached client's profile controls automatic help. A phone attaching removes
**automatic** sheets; it preserves manually opened ones. Simultaneous phone and
desktop users should use separate sessions if they need different layouts.

## Everyday workflows

### Make Vim feel familiar

`:SkHelp` opens an action menu with the corresponding native Vim commands.
`:SkPractice` creates disposable exercises; your files stay in their own tabs.
Use `:SkReplace` for literal find/replace with confirmation, `:SkSelect paragraph`
to select down to the next blank line, and `:SkSelect match` to select up to the
next search match. `:[range]SkCopy` copies lines, including through tmux/SSH;
`:SkShell` opens a shell. `:SkColumns 2`, `3` or `4` arranges a new editing tab.
The guide explains native equivalents so these commands lead into Vim fluency.
Existing user mappings and command definitions win.

### Phone and SSH sessions

On Termius use `t NAME`, `t next`, `t zoom`, `t split down` and `td`. These
need no modifier chords. `sk help tmux` and `sk help vim` provide the same
guides as F1/F2. In vanilla mode narrow help uses a temporary tmux window;
`q` restores your work. In enhanced mode the phone profile disables
automatic sidebars. Set `CHEAT_CLIENT=phone`, then `cheat register`.

Optional SSH auto-attach: put these **before** the shell-kit source block in
your Bash/Zsh startup file:

```sh
export SHELL_KIT_AUTO_TMUX=1
export SHELL_KIT_TMUX_SESSION=main
```

This runs once per interactive SSH shell with a terminal, never inside tmux,
and detaching returns to the shell. `SHELL_KIT_NO_AUTO_TMUX=1` skips it. It does
not run for SCP, SFTP or noninteractive SSH commands. New installs leave it off.

### Keep track of resources

`t status` reports panes, descendant processes, CPU and memory per session.
`t prune 7` previews sessions inactive for at least seven days; only
`t prune 7 --apply` removes eligible sessions after rechecking. Attached clients,
running/background/stopped jobs, editors, linked windows, and uncertain process
data are protected. CPU is a lifetime average; RSS can double-count shared
memory. This is a snapshot, not a live profiler. No cleanup is scheduled.
An idle shell's unsaved variables/history can still disappear when its session
is removed; inspect the preview before applying. Portable process information
cannot prove that a shell is at its prompt rather than running a builtin.

`sk agents` shows recognizable local agent process names and resource usage.
`sk agents HOST ...` checks only the SSH hosts you name, using existing SSH
configuration and noninteractive authentication. It never collects command-line
arguments, prompts or pane contents. Process presence cannot establish task
progress, and generic Node/Python process names may hide a CLI; use the provider's
UI for task status and `t status` for session resource context.

### Save, copy, ask

```sh
some-command | sk tmp push    # save exact output bytes; prints a private path
sk tmp peek                  # read newest without removing it
sk tmp pop                   # print newest, then remove on successful output
sk tmp path                  # use the saved file in another command
sk tmp peek | sk clip copy   # clipboard copy
sk clip paste | sk tmp push  # local clipboard to the stack
sk ask codex 'How does ciw work in Vim?'
sk ask claude 'Explain tmux windows versus panes'
sk ask agy 'Explain git restore --staged'
```

Scratch files live under `${XDG_CACHE_HOME:-~/.cache}/shell-kit/stack`, with
private directory/file permissions. They persist across shells until popped,
dropped, or removed by cache cleanup; this is not encrypted storage. A short
lock prevents concurrent pushes/pops from corrupting order. `sk tmp help`
explains the commands. Avoid `pop | ...` when a downstream command could fail:
use `peek`, then `drop` after success.

Clipboard copy uses `pbcopy`, Wayland or X11 locally, then tmux or OSC 52 over
SSH. Remote copying requests the terminal's permission; success creating a
tmux buffer does not prove the OS clipboard changed. `sk clip buffer` reads
that buffer. Remote clipboard reading is unavailable. For Apple Terminal over
SSH use `ssh HOST 'COMMAND' | pbcopy` from your Mac.

AI questions use your installed CLI and its own sign-in, default model and
usage allowance. They run in an empty temporary working directory, without
implicitly attaching your repository, history or clipboard. Codex uses read-only
mode and ignores user config; Claude disables tools/MCP; Antigravity uses its
plan/sandbox flags. Provider policies still apply. Successful answers go to
stdout and the scratch stack; failures leave the stack unchanged. Outputs are
never executed. Wrappers are tested with fake providers without spending API
credits. Use the provider directly when you need project context.
[Codex noninteractive mode](https://learn.chatgpt.com/docs/non-interactive-mode)
documents its output and sandbox options; other wrappers follow CLI `--help`.

`sk git` shows status. `sk git diff`, `staged`, `log`, `branches`, `worktrees`,
and `undo` are small review/recovery views; none commits, resets or pushes.

### Terminal and credential setup

`sk doctor` reports the detected shell/terminal and available tools without
printing config contents. `sk term` gives app-specific guidance; use
`sk term ghostty`, `iterm`, `terminal` or `phone` when SSH obscures the app.
`SHELL_KIT_TERMINAL` overrides detection. `cheat terminal` covers Option/Alt,
function keys, Ghostty shell integration and terminfo. Settings are explicit
recipes, preserving the terminal's existing configuration.

`sk auth` checks whether the current SSH agent socket works without printing
keys, fingerprints or tokens. `cheat credentials` explains OS keychains,
per-device keys, tmux reconnects and host-specific agent forwarding.
After reconnecting SSH, `sshrefresh` updates the current shell from tmux's
session agent socket if it still exists, without evaluating environment output.

## Install / update

Run from your checkout (Bash 3.2 or newer):

```sh
bash install.sh
```

Use **arrow keys** to move, **Space** to select components, and **m** to switch
between vanilla and enhanced mode. **Enter** shows the proposed changes;
**y** applies them. **q**, Ctrl-C, or declining confirmation leaves configs alone.
The next run restores the saved selection. Unchecking a component removes its
managed integration. Installation applies the selected components individually.
Selecting tmux or an editor also selects References; unchecking References
unchecks those dependent integrations. The preview shows the complete selection.

| Component | Vanilla dependencies | Enhanced additions |
|---|---|---|
| Shell helpers / configs | Bash, awk, grep, find, sort, tr | None; uses rg when available; `pgp` needs gpg |
| References / shell F1–F6 | Bash, cat; less optional | Python 3, less, private Rich environment |
| Tmux keys / session picker | References, tmux >=3.2 | fzf |
| Vim / Neovim references | References, Vim with scripting or Neovim | None |
| Agent reference skill | Standard file utilities | None |

The manager checks installed commands first. It reports whether Brew or apt-get
exists, but never invokes either, uses sudo, or installs system packages.
Use your machine's existing tools or leave unavailable components unchecked.
Enhanced mode shows any required private `venv`/pip setup in the confirmation
plan; that setup needs network access and a Python installation with `venv`.
Vanilla never invokes Python, pip, Brew or apt.

For an agent or a noninteractive terminal, preview a specific selection first:

```sh
bash install.sh --components helpers,references,skill --mode vanilla --dry-run
bash install.sh --components helpers,references,skill --mode vanilla --yes
bash install.sh --uninstall --dry-run
bash install.sh --uninstall --yes
```

`--components` takes the complete desired selection on one line. Empty lists
and empty entries are rejected. Use `--uninstall` to remove all components.
Required References are included automatically. Omitting other previously
selected components removes them. `--yes` explicitly approves
the displayed plan; without it, applying requires a terminal confirmation.
`--dry-run` does not change the checkout or installed configuration.

Managed source blocks preserve the surrounding configuration, dotfile symlinks,
and permissions. The installer checks all blocks for malformed markers and
validates destinations before changing configs. Backups and a `files.tsv` index
are kept in `~/.local/state/shell-kit/backups/YYYYMMDD_HHMMSS`; the index maps each
numbered backup to the original target path. Do not share these private backups.
A backup directory is created only when a file is actually replaced, so a rerun
that changes nothing leaves none; the ten most recent are kept by directory
modification time, including backups from older shell-kit versions.
Unexpected write failures can leave some components applied; retain the reported
backups, correct the filesystem problem, and rerun the same selection.

The manager respects `$ZDOTDIR`, `$XDG_CONFIG_HOME` for Neovim/tmux, an existing
`~/.vim/vimrc`, and Bash's active login profile. It records managed paths so a
later uninstall can remove its blocks even after config locations change.
Unrelated conflicting files/links are preserved and reported. Protected optional
skill discovery directories are skipped. Existing aliases and functions win:
helpers only fill names that are still free, and that includes the `ls`/`ll`
aliases a distribution's default rc file already defines. An installed starship
is started; without it the fallback prompt only replaces an unset or built-in
default prompt, never one your rc file set.

Open a **new shell/editor** after saving. In a running tmux server, source the
active tmux configuration to load added bindings. Removing a component does not
unbind keys already loaded in a running shell/editor/server: they clear on its
next restart. Never kill a live server containing work just to refresh bindings.

The checkout stays in place, linked from `~/.local/share/shell-kit`. Update it
there, then rerun the manager. A previous `install.py` installation is recognized;
the new Bash installer replaces that installer and does not need it to migrate.

### Configure remote clients locally

Enhanced mode only: no machine names, addresses, SSH keys or network assumptions
are in this repo. `~/.config/shell-kit/clients.json` is an optional, **untracked** mapping
from SSH source address to `macbook`, `desktop` or `phone`. You can add the
current client without hardcoding an address in any shared file:

```sh
# Run in an SSH shell connected from the client you want to recognize.
python3 - <<'PY'
import json, os
from pathlib import Path
path = Path.home() / '.config/shell-kit/clients.json'
path.parent.mkdir(parents=True, exist_ok=True)
data = json.loads(path.read_text()) if path.exists() else {}
data[os.environ['SSH_CONNECTION'].split()[0]] = 'macbook'
path.write_text(json.dumps(data, indent=2) + '\n')
PY
cheat register
```

An explicit shell override is also supported:

```sh
export CHEAT_CLIENT=phone       # or macbook / desktop
cheat register                 # register before starting or attaching tmux
cheat profile                  # show effective profile
```

Addresses may change or be shared behind a jump host. In that case, use an
explicit profile in the remote terminal startup command, then start a login
shell. SSH doesn't provide a trustworthy device-type label automatically.
Unknown remote clients default to no automatic help. The registration uses the
outer shell's TTY, so a detached session doesn't retain the first client's
identity forever. Because the system reuses TTY names, a registration expires
after 30 days rather than handing an old profile to a new client on the same
TTY; a shell open longer than that loses automatic help until you rerun
`cheat register`.

## Helpers

```sh
aliases grep            # loaded aliases/functions containing grep
aliases l               # names starting with l (single-letter query)
aliases ssh             # name or body contains ssh
sfind 'needle' .         # literal match, full paths, ±1 line, highlighting
dfind 'partial-name' .  # full matching directory paths
pfind 'needle' log.txt  # each match through the next blank line
configs                 # existing config candidates, listed once
configs deps -f ~/.bashrc
configs deps            # source tree for the current shell
configs open ~/.bashrc  # open with your editor

tl                      # sessions with windows, idle time, command, path
tl studio               # search name, running command or working directory
tmenu                   # session manager with window preview
tn project              # new session; switches safely inside tmux
ta project              # attach or switch; name or unambiguous pattern
ta                      # reattach the most recent session
ta project:2            # exact session, that window
td                      # detach without stopping work
tk project              # kill a session; tk project:2 kills one window
tfreeze project         # suspend the work running in its panes
tthaw project           # resume it
```

For `tk SESSION:WINDOW`, supply the exact session name and either the full
window name or its index. Both parts are required. Window prefixes, globs
and pane selectors are refused.
Quote a target containing spaces so the shell passes one argument.

In enhanced mode `tmenu` is an fzf list: Enter attaches or switches, Ctrl-N
creates a session, Ctrl-R renames the highlighted one and Ctrl-X kills it after a
y/N confirmation; a blank answer cancels. fzf older than 0.19 gets the list
without those keys. Vanilla mode opens tmux's own chooser, where `x` kills.

`tn` starts the tmux server inside its own systemd scope
(`shell-kit-tmux.scope`), so closing the terminal — or systemd-oomd reclaiming
it under memory pressure — no longer takes every session with it. Only the
server is wrapped, since it forks every window and pane, and they inherit the
cgroup. `SHELL_KIT_TMUX_SCOPE=off` opts out; without systemd this is a plain
`tmux` call.

`tfreeze` releases CPU but not memory: suspended processes keep their pages, so
kill a session to reclaim RAM. It signals the pane's descendants rather than
its process group, because job control gives each job a group of its own.

`tl` and `ta` share one implementation, `tsessions`, so the same search is
available when reconnecting from another machine:

```sh
# Interactive login, then search and attach as usual:
ta studio

# One-shot from another machine. Startup files skip non-interactive shells,
# so the runtime directory is not on PATH; name the command in full:
ssh HOST -t '$HOME/.local/share/shell-kit-runtime/bin/tsessions attach studio'
ssh HOST '$HOME/.local/share/shell-kit-runtime/bin/tsessions list'
```

`-t` is required to attach: tmux needs a terminal. Single quotes keep `$HOME`
for the remote shell to expand.

A pattern picks an exact session name first, then a name prefix, then any
session whose name, running command or pane directory contains it. The last is
what identifies a session when tmux has auto-named them `0`, `1`, `2`. An ambiguous pattern lists the
candidates and changes nothing rather than attaching to a guess.

`aliases` inspects the current shell, including sourced definitions, rather
than guessing which dotfiles are active. It does not evaluate file contents.
Do not share its output without checking for sensitive values in your own
aliases. The search helpers treat their terms literally; raw `rg` remains
available for regular expressions. `sfind` uses ripgrep and its normal ignore
rules when available; its standard grep fallback searches hidden and ignored
files too, so start from a specific directory; `dfind` traverses directories except `.git` and does not follow symlinks.

### PGP identities

`pgp` wraps gpg for people who keep more than one identity — for example a
real-name key and a pseudonymous one — and loads only when gpg is installed.

```sh
# In your rc file, once: name your keys by fingerprint, pick a default.
PGP_IDENTITIES='me=<FPR> anon=<FPR>'
PGP_IDENTITY=me

pgp ids                 # secret keys with name, expiry, ownertrust; * = active
pgp use anon            # switch this shell; pgp use - falls back to gpg default-key
pgp new 'Name <email>'  # ed25519 sign + cv25519 encrypt, 3-year expiry
pgp sign [-d] [FILE]    # clearsign, or detached .asc
pgp encrypt -r bob FILE # to bob and to yourself; -k pastes an unknown key
pgp verify [FILE | SIG DATA]
pgp doctor              # agent, GPG_TTY, ownertrust, expiry, pass recipients
```

Signing and encryption always pass the active identity to gpg explicitly, so
`default-key` in gpg.conf never signs on behalf of another identity, and
"yourself" as a recipient means the identity in use. Recipient key IDs are
visible in every message, so a pseudonymous message never lists your real key.
`--hide` (gpg `--throw-keyids`) removes them altogether. An uncertified
recipient is refused until you check its fingerprint and run
`gpg --lsign-key`, or pass `--trust-anyway`. When the signer's key is missing,
`verify` asks before it contacts keys.openpgp.org.

`pgp doctor` explains the failure most likely to bite `pass`: your own key's
ownertrust has dropped below *ultimate*, so `gpg --batch --encrypt` reports
"Unusable public key". `pgp trust ID` restores it, and only for keys whose
secret part you hold.

`configs` is part of Helpers in both modes. Reload your shell after installation
so its wrapper can identify the calling Bash/Zsh, login status and `ZDOTDIR`.
Without the wrapper it uses `$SHELL` and assumes an interactive non-login shell.
Paths are terminal hyperlinks when output goes to a terminal, and plain paths
when piped. Your terminal handles `file://` links; on SSH it may need remote-file
support. `configs open FILE` uses `$VISUAL`/`$EDITOR` (an executable path or command
with simple space-separated arguments), then macOS `open -t` or Linux `xdg-open`.
The latter uses your desktop file association, which you can set to a text editor.

Plain `configs` lists existing candidates once and summarizes missing paths,
unresolved sources and incomplete scans. These are not startup error reports:
references inside uncalled functions and unmet conditions are candidates too.

In `configs deps`, each indented child is a possible file sourced by its parent; line numbers point
to the source statement. The scanner follows `.` and `source`, quoted paths,
exported variables, simple assignments within a file, and `${VAR:-fallback}`.
It never runs config code. Conditions, functions, shell options, runtime changes
to directories/variables and computed paths prevent a static scan from proving
exactly what was loaded. Dynamic sources are marked unresolved; complex heredocs
or multiline quotes stop that file's scan with a separate “scan stopped” marker. Variables assigned
by one file are not propagated into another. This is a startup/source map, not
an execution trace or a scan of every application's settings.

`-f` chooses one root; `-d DIRECTORY` requires an existing directory and visits regular files recursively (except `.git`
and symlinks). Together, `-d` resolves a relative `-f`. Relative source paths use
the invocation working directory and shell search order, not the config's parent
directory. Source cycles and repeated files are marked; recursion stops at 32
levels. Keep directory scans focused on your shell config directory.

The `legacy/` directory preserves reviewed, portable existing Python utilities
and their tests. Machine-specific fleet wrappers and whole dotfiles stay on
the original machine; their defaults don't belong in a portable toolkit.

## Windows (PowerShell 7)

`windows/shell-kit.ps1` brings the same habits to a Windows prompt: readline
keys (Emacs mode, bash-style Tab), `ls`/`ll`/`l`/`la`, `fif`, `sfind`, `dfind`,
`pfind`, `aliases`, `cheat` with F1–F6, plus `which`, bash's `type` and
`export`. When GNU tools are installed (for example `scoop install
uutils-coreutils grep less ripgrep fd bat fzf`, or Git for Windows'
`usr\bin`), `rm -rf`, `mkdir -p`, `cat`, `sort`, `find`, `diff` and friends run
the real tools instead of PowerShell's look-alike aliases. tmux and `pgp` have
no Windows build, so `tn`, `ta`, `tl`, `tk`, `td`, `tfreeze`, `tthaw`, `tmenu`,
`tmux` and `pgp` run the shell-kit versions inside WSL, from the current folder.

Add it to `$PROFILE`, after your own definitions (yours win) and before your
own key bindings (its Emacs mode resets the key map):

```powershell
$SHELL_KIT = '\\wsl.localhost\Ubuntu\home\YOU\path\to\shell-kit'
. ([scriptblock]::Create((Get-Content -Raw "$SHELL_KIT\windows\shell-kit.ps1")))
```

It is run as text because the default RemoteSigned policy refuses to
dot-source scripts from `\\wsl.localhost`. Point `$SHELL_KIT` at the real
checkout: Windows cannot follow a Linux symlink such as
`~/.local/share/shell-kit` across that share. A checkout on a Windows drive
can be dot-sourced directly, without `$SHELL_KIT`. `SHELL_KIT_WSL_DISTRO`
selects a distribution other than the default; `SHELL_KIT_SHEETS` overrides
the sheet folder.

## Edit and extend

```sh
cheat edit tmux          # edit a private copy with $VISUAL/$EDITOR
cheat list              # list sheets, pinned first
cheat menu              # choose by number/name, or /search
cheat search clipboard  # literal search across all effective sheets
cheat pin vim           # move Vim to the front; unpin vim reverses it
cheat path vim          # print the effective guide path
```

Private guides live in `${XDG_CONFIG_HOME:-~/.config}/shell-kit/sheets` and
override bundled guides of the same name. `cheat edit NAME` creates a guide or
copies the bundled version on its first edit. Updates preserve these notes;
private copies do not automatically inherit upstream guide edits. Move your
private file aside to return to the bundled guide. Pins live alongside them.
Search and ordering are rebuilt on demand, with no index or background watcher.

For a reusable contribution, add `sheets/NAME.md` to get `cheat NAME`; no registry
or build step is needed.
Keep lines at most 80 characters, put daily shortcuts first, group arrow
navigation on one line, and link to official documentation for deeper topics.
F1–F6 are the initial bindings; new sheets don't consume keys automatically.

The `tmux-reference` skill is linked into standard Codex, Claude, shared agents,
Gemini and Antigravity discovery directories by the installer. Other harnesses
can link `skills/tmux-reference` into their SKILL.md discovery location. Restart
or refresh the harness's skill discovery after installation.

Sheila shows today's tip at the top of the tmux reference. It comes directly
from the sheet's compact shortcuts, so edits stay in sync. `cheat tip` prints
it on demand; `CHEAT_TIPS=0` disables the inserted tip. Tips never intercept
keyboard input or create an extra pane. Phone profiles don't auto-open help.

## Verify

One command runs every check this machine can support:

```sh
python3 -B tests/run_all.py
```

Python is the test harness only, never part of installation. A missing optional
dependency is reported as a skip with its reason, not a failure, so the same
command is correct on a machine without tmux, fzf or the Rich environment.

| Tier | Additionally needs | Suites |
|---|---|---|
| Helpers and teaching | Bash, awk, ps, Git; editor/tmux as applicable | `helpers_check`, `reference_library_check`, `tmux_workspace_check`, `vim_actions_check` |
| Installer and scanner | Bash, standard Unix tools | `install_check`, `install_keys`, `configs_check`, `legacy` |
| Portability | Bash, standard Unix tools, optional tmux and editor integrations | `portability_check` |
| Session lifecycle | tmux >= 3.2, a systemd user manager for scope checks only | `tsessions_check` |
| Vanilla integration | tmux >= 3.2, less, an editor | `pty_check:vanilla`, `shell_keys:vanilla` |
| Enhanced | fzf, the private Rich environment | `render_check`, `check`, `pty_check:enhanced`, `shell_keys:enhanced` |
| Windows | PowerShell 7 (`pwsh`, or `pwsh.exe` via WSL interop) | `windows_check` |

Name fragments select a subset, and a wedged PTY suite is capped rather than
left to hang:

```sh
python3 -B tests/run_all.py configs render
SHELL_KIT_TEST_TIMEOUT=120 python3 -B tests/run_all.py
```

Every suite remains a standalone script, for example `python3 -B tests/check.py`
or `python3 -B tests/pty_check.py vanilla`.

Checks use a temporary HOME and isolated tmux socket, never the live server.
Use `SHELL_KIT_TEST_BASH=/path/to/bash` for installer/selector checks, and put
that Bash binary first in PATH to exercise its function-key bindings.
On Bash 3.2, F1-F6 use internal Ctrl-X1 through Ctrl-X6 Readline macros to avoid
that version's limit on long `bind -x` key sequences.
Reference sources: [tmux manual](https://man.openbsd.org/tmux.1),
[Vim help](https://vimhelp.org/), and
[ripgrep guide](https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md).

Regular Vim was also checked on Linux by downloading matching `vim`,
`vim-runtime` and `vim-common` packages and extracting them with `dpkg-deb -x`
into a temporary prefix, without a system install. Point `VIMRUNTIME` at that
prefix's `usr/share/vim/vim91` and place a wrapper for `usr/bin/vim.basic` first
in `PATH` to run the editor/PTY checks against full Vim instead of a `vim` alias
that launches Neovim. Use the runtime directory matching your downloaded version.
