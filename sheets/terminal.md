# Terminal setup · keep the native behavior

`sk doctor` shows detected tools · `sk term` gives app-specific tips.

## Four layers, four kinds of shortcut

- Terminal app: fonts, tabs, OS clipboard, scrollback.
- Shell (Bash/Zsh): commands, history, completion and aliases.
- tmux: persistent sessions, windows and panes.
- Vim: text, buffers, editing splits and modes.

The app must send a key before tmux or Vim can use it. When macOS takes F1,
try Fn-F1, or type `sk help tmux`. Help closes with `q`.

## iTerm2 on Mac

In Settings > Profiles > Keys, set Left Option to Esc+ to make shell Alt
shortcuts work. Leave Right Option available for accents if you need them.
Cmd-F searches terminal scrollback; `/` searches a help pager or Vim buffer.
Use the terminal's clipboard permissions for remote OSC 52 copying.

## Ghostty on Mac or Linux

Use its native shell integration for prompt navigation and working directories.
For Mac Option/Alt and an optional scrollback-file shortcut, add to your own
Ghostty config after checking for existing bindings:

```ini
macos-option-as-alt = left
keybind = ctrl+shift+s=write_scrollback_file:open
```

`ghostty +show-config --default --docs` documents your installed version.
Config locations vary by release; newer versions accept `config.ghostty`,
and `config` remains a compatibility path. Keep existing configs in place.

Apple's Bash 3.2 cannot use automatic injection. Ghostty documents this manual
integration near the top of `.bashrc`:

```sh
if [ -n "${GHOSTTY_RESOURCES_DIR-}" ]; then
    . "$GHOSTTY_RESOURCES_DIR/shell-integration/bash/ghostty.bash"
fi
```

Modern Bash/Zsh normally use Ghostty's automatic integration. Avoid installing
a second prompt framework just for these features.

## Apple Terminal

Settings > Profiles > Keyboard: enable **Use Option as Meta key**.
Local `sk clip copy` uses `pbcopy`. To copy remote output, run on the Mac:

```sh
ssh HOST 'COMMAND' | pbcopy
```

## Termius on iPhone

Save snippets for `t`, `t main`, `t next`, `t zoom`, `td`, and `sk help vim`.
Set `CHEAT_CLIENT=phone` on the remote shell and run `cheat register`.
Help stays manual; narrow screens use a temporary window instead of a sidebar.
`t zoom` toggles full-screen focus without deleting the other panes.
The session/window layout is shared with anyone attached from a desktop.

## SSH displays strange keys or colors

`sk doctor` checks whether this host knows `$TERM`. Do not globally overwrite
TERM in `.bashrc`: that breaks terminals that already work. For one connection
to a host lacking your terminal's terminfo, try:

```sh
TERM=xterm-256color ssh HOST
```

If that works, install matching terminfo using your terminal's documented
method. SSH cannot reliably identify a phone or Mac app: use
`SHELL_KIT_TERMINAL=phone` (or `ghostty`, `iterm`, `terminal`) for setup tips.

[Ghostty integration](https://ghostty.org/docs/features/shell-integration)
· [Ghostty options](https://ghostty.org/docs/config/reference)
· [iTerm clipboard](https://iterm2.com/documentation-escape-codes.html)
