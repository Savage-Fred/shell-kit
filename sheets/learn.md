# Learn the terminal, one move at a time

## A pocket-sized reference

`cheat menu` choose a numbered guide; no modifier keys needed.\
`cheat search clipboard` find an action across all guides.\
`cheat tmux` or `cheat vim` open directly; **q** closes help.\
In help: **/** search, **n** next match, **g** top, arrows scroll.

On a narrow tmux screen, help uses a full temporary window. Close with
**q** to return to work. Turning the phone resizes that window.
Automatic help stays off for phone and unknown SSH profiles.

## Make the guide yours

```sh
cheat pin vim           # move Vim to the top of list/menu/search
cheat pin tmux          # most recently pinned comes first
cheat unpin vim         # restore alphabetical position
cheat edit vim          # edit a private copy; bundled guide stays intact
cheat edit my-notes     # create your own guide
cheat path my-notes     # print its filename
```

Personal guides live in `$XDG_CONFIG_HOME/shell-kit/sheets`, or
`~/.config/shell-kit/sheets`. They override guides with the same name.
Edits appear the next time you open help. To restore a bundled guide,
rename your personal copy. Pins are saved in that folder's `.pins` file.

Set `VISUAL` or `EDITOR` to an editor executable, optionally with simple
space-separated arguments. For quoted arguments, use an editor wrapper.

## Tmux: where am I?

A **session** is a project that survives disconnects. A **window** is a
tab inside it. A **pane** divides one window into related work areas.

Start with one session, two windows, and no pane splits. Learn these:

- `tmenu` find and attach a session.
- `Prefix c` create a window; `Prefix n` move to the next one.
- `Prefix d` detach and leave your work running.
- `Prefix z` make the current pane fill the screen; repeat to restore.

**Prefix** usually means Ctrl-b: press and release it, then the next key.
Check your binding with `tmux show-options -gv prefix`.
On a phone, the typed commands and numbered menus avoid function keys.

## Vim: verbs and objects

Press **Escape** to return to Normal mode. Then combine a verb with a
movement or object: **d** delete, **c** change, **y** copy.

- `dw` delete to the next word; `cw` change to the next word.
- `ciw` change inside the current word; `ci"` inside quotes.
- `dd` delete a line; `yy` copy a line; `p` paste after the cursor.
- `u` undo. Try it after each edit until this feels natural.

Use `cheat vim` for guided tasks, selections, side-by-side editing and
clipboard commands. Practise on a scratch file before editing real work.

## A five-minute practice loop

1. Attach a tmux session, create another window, and switch back.
2. Open a scratch file with `vim`, press `i`, and type a few lines.
3. Press Escape. Try `ciw`, then Escape, then `u`.
4. Save with `:w`. Leave Vim with `:q`.
5. Detach tmux and attach again. Your windows are still there.

Repeat tomorrow. Add the one action you keep forgetting to your private guide.
