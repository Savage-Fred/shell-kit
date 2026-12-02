#!/usr/bin/env python3
"""Editor actions on isolated Vim/Neovim, with real terminal prompt checks."""
import fcntl
import os
from pathlib import Path
import pty
import select
import shutil
import signal
import struct
import subprocess as sp
import tempfile
import termios
import time

ROOT = Path(__file__).resolve().parents[1]


def quoted(value):
    return "'" + str(value).replace("'", "''") + "'"


def editors():
    found = []
    for name in (os.environ.get('SHELL_KIT_TEST_VIM'), 'vim', 'nvim'):
        path = shutil.which(name) if name else None
        if path and os.path.realpath(path) not in [os.path.realpath(p) for p in found]:
            found.append(path)
    return found


def fixture(home):
    runtime = home / '.local/share/shell-kit-runtime/bin'
    runtime.mkdir(parents=True)
    (home / '.local/share/shell-kit').symlink_to(ROOT, target_is_directory=True)
    (runtime / 'cheat').write_text(
        '#!/bin/sh\ncase "$1" in\n'
        ' profile) printf "phone\\n";;\n'
        ' path) printf "%s\\n" "$SHELL_KIT_TEST_SHEET";;\n'
        ' *) exit 1;;\nesac\n')
    for file in runtime.iterdir():
        file.chmod(0o755)
    clipboard_tools = home / 'clipboard-tools'
    clipboard_tools.mkdir()
    (clipboard_tools / 'pbcopy').write_text(
        '#!/bin/sh\n[ -z "$SHELL_KIT_TEST_COPY_FAIL" ] || exit 1\n'
        'cat > "$HOME/copied"\n')
    (clipboard_tools / 'sk').write_text('#!/bin/sh\ntouch "$HOME/foreign-sk-called"\nexit 1\n')
    for file in clipboard_tools.iterdir():
        file.chmod(0o755)
    (home / 'personal-sheet.md').write_text('# Personal reference\nLocal override\n')
    env = dict(os.environ, HOME=str(home), SHELL='/bin/sh', TERM='xterm-256color',
               XDG_CONFIG_HOME=str(home / '.config'),
               XDG_STATE_HOME=str(home / '.local/state'),
               XDG_DATA_HOME=str(home / '.local/share'),
               XDG_CACHE_HOME=str(home / '.cache'),
               NVIM_LOG_FILE=str(home / 'nvim.log'),
               PATH=str(clipboard_tools) + os.pathsep + os.environ['PATH'],
               SHELL_KIT_TEST_SHEET=str(home / 'personal-sheet.md'))
    for key in ('TMUX', 'TMUX_PANE', 'BASH_ENV', 'ENV', 'ZDOTDIR',
                'SSH_CONNECTION', 'SSH_CLIENT', 'SSH_TTY', 'VIMINIT', 'EXINIT'):
        env.pop(key, None)
    return env


def headless(editor, home, env):
    script = home / 'checks.vim'
    result = home / 'result'
    log = home / 'editor.log'
    script.write_text('''set nocompatible nomore columns=180 lines=50
nnoremap <F2> :let g:user_key = 1<CR>
inoremap <F2> keep-insert
xnoremap <F2> keep-visual
command SkShell let g:user_shell = 1
''' + 'source ' + str(ROOT / 'integrations/vim.vim') + '\n' + '''
call assert_equal(':let g:user_key = 1<CR>', maparg('<F2>', 'n'))
call assert_equal('keep-insert', maparg('<F2>', 'i'))
call assert_equal('keep-visual', maparg('<F2>', 'x'))
call assert_match('ShellKitSheet', maparg('<F1>', 'n'))
SkShell
call assert_equal(1, g:user_shell)
call setline(1, ['alpha', 'beta', '   ', 'gamma', 'delta'])
let original = bufnr('%')
let original_win = win_getid()
vnew
call setline(1, 'unsaved other file')
let other = bufnr('%')
call win_gotoid(original_win)
let old_windows = gettabinfo(1)[0].windows
for column_count in [2, 3, 4]
  execute 'SkColumns ' . column_count
  call assert_equal(2, tabpagenr('$'))
  call assert_equal(column_count, winnr('$'))
  call assert_equal(repeat([original], column_count), tabpagebuflist())
  tabclose
  call assert_equal(old_windows, gettabinfo(1)[0].windows)
  call assert_equal(['unsaved other file'], getbufline(other, 1, '$'))
endfor
SkColumns 0
SkColumns 5
call assert_equal(1, tabpagenr('$'))
set columns=35
SkColumns 2
call assert_equal(1, tabpagenr('$'))
set columns=180

call cursor(1, 2)
SkSelect paragraph
normal! y
call assert_equal("alpha\\nbeta\\n", @")
call cursor(4, 2)
SkSelect paragraph
normal! y
call assert_equal("gamma\\ndelta\\n", @")
call cursor(3, 1)
SkSelect paragraph
call assert_equal('c', mode())
call setline(1, ['start aéTARGET rest', 'more', 'TARGET final'])
3,$delete _
call append(2, 'TARGET final')
let @/ = 'TARGET'
call cursor(1, 1)
SkSelect match
normal! y
call assert_equal('start aé', @")
call assert_equal('TARGET', @/)
call cursor(2, 1)
SkSelect match
normal! y
call assert_equal("more\\n", @")
call cursor(3, 1)
SkSelect match
call assert_equal([3, 1], getpos('.')[1:2])
set selection=exclusive
call cursor(1, 1)
SkSelect match
normal! y
call assert_equal('start aé', @")
set selection=inclusive

call setline(1, ['a/b & c', 'two é lines', 'third'])
let prior_register = @"
2,3SkCopy
call assert_equal(['two é lines', 'third'], readfile(expand('~/copied')))
call assert_equal(prior_register, @")
SkCopy
call assert_equal(['a/b & c', 'two é lines', 'third'], readfile(expand('~/copied')))
let $SHELL_KIT_TEST_COPY_FAIL = '1'
SkCopy
call assert_equal(['a/b & c', 'two é lines', 'third'], readfile(expand('~/copied')))
let $SHELL_KIT_TEST_COPY_FAIL = ''
call assert_equal(0, filereadable(expand('~/foreign-sk-called')))
call assert_equal('', v:errmsg)
setlocal readonly
SkReplace
call assert_equal(['a/b & c', 'two é lines', 'third'], getline(1, '$'))
setlocal noreadonly

SkRef vim
call assert_equal(original_win, win_getid())
let sheet = filter(getwininfo(), 'getwinvar(v:val.winid, "shell_kit", "") == "vim"')[0]
call assert_equal(['# Personal reference', 'Local override'], getbufline(sheet.bufnr, 1, '$'))
call assert_equal(0, getbufvar(sheet.bufnr, '&modifiable'))
SkRef vim
call assert_equal(old_windows, gettabinfo(1)[0].windows)
set columns=60
SkRef vim
call assert_equal(2, tabpagenr('$'))
call assert_equal('vim', w:shell_kit)
normal q
call assert_equal(original_win, win_getid())

SkHelp
call assert_equal(2, tabpagenr('$'))
call assert_equal('menu', w:shell_kit)
normal! 4G
execute "normal \\<CR>"
call assert_equal('nofile', &buftype)
call assert_equal('wipe', &bufhidden)
call assert_match('VIM PLAYGROUND', getline(1))
call setline(1, 'learning is editable')
close
call assert_equal(original_win, win_getid())
call assert_equal(['a/b & c', 'two é lines', 'third'], getbufline(original, 1, '$'))
call assert_equal(1, getbufvar(original, '&modified'))
call assert_equal(['unsaved other file'], getbufline(other, 1, '$'))
SkHelp
normal q
call assert_equal(original_win, win_getid())
''' + 'call writefile(v:errors, ' + quoted(result) + ')\nqa!\n')
    done = sp.run([editor, '-u', 'NONE', '-i', 'NONE', '-n', '-es',
                   '-V1' + str(log), '-S', str(script)], env=env,
                  text=True, capture_output=True, timeout=30)
    failures = result.read_text() if result.exists() else 'Editor did not finish assertions'
    assert done.returncode == 0 and not failures, failures + '\n' + done.stderr + '\n' + log.read_text()
    print('PASS: ' + editor + ' commands, personal references, ranges, selections, '
          'columns, mobile tabs, scratch lessons, key and buffer preservation')


def interactive(editor, home, env):
    """Confirm substitution through the real prompt; queued input is not a user."""
    edited = home / 'edit.txt'
    edited.write_text('a/b a/b a.b\na/b A/B\n')
    rc = home / 'prompt.vim'
    rc.write_text('set nocompatible nomore noswapfile shortmess+=I\n'
                  'set gdefault ignorecase\n'
                  'set nomagic\n'
                  "if !has('nvim') | set cpoptions+=/ | endif\n"
                  "if !has('nvim') && exists('+edcompatible') | set edcompatible | endif\n"
                  'source ' + str(ROOT / 'integrations/vim.vim') + '\n')
    pid, fd = pty.fork()
    if pid == 0:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack('HHHH', 32, 100, 0, 0))
        os.execve(editor, [editor, '-u', str(rc), '-i', 'NONE', '-n', str(edited)], env)
    output = bytearray()

    def drain():
        while select.select([fd], [], [], .05)[0]:
            try:
                block = os.read(fd, 65536)
            except OSError:
                return
            if not block:
                return
            output.extend(block)

    def until(predicate, label):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            drain()
            if predicate():
                return
        raise AssertionError(label + '\n' + repr(bytes(output[-4000:])))

    def send(text):
        output.clear()
        os.write(fd, text.encode())

    def snapshot(name):
        path = home / name
        send(':call writefile(getline(1,"$"), ' + quoted(path) + ')\r')
        until(path.exists, 'write snapshot ' + name)
        return path.read_text()

    def replace(before, after, answers='a', command='SkReplace'):
        send(':' + command + '\r')
        until(lambda: b'Literal text to find' in output, 'find prompt')
        send(before + '\r')
        until(lambda: b'Replace with' in output, 'replacement prompt')
        send(after + '\r')
        until(lambda: b'y/n/a/q/l' in output or b'(y)es/(n)o/(a)ll' in output,
              'confirmation prompt')
        send(answers)
        drain()

    try:
        until(lambda: b'a/b' in output, 'editor startup')
        replace('a/b', 'c&d~\\x|echo BAD')
        changed = snapshot('changed')
        assert changed == 'c&d~\\x|echo BAD c&d~\\x|echo BAD a.b\nc&d~\\x|echo BAD A/B\n', changed
        send('u')
        assert snapshot('undone') == edited.read_text(), 'replacement was not one undo step'
        replace('a/b', 'literal', 'nq')
        assert snapshot('declined') == edited.read_text(), 'no/quit still changed a match'
        send(':SkReplace\r')
        until(lambda: b'Literal text to find' in output, 'cancel prompt')
        send('\r')
        drain()
        assert snapshot('cancelled') == edited.read_text(), 'empty search did not cancel'
        replace('a.b', 'DOT')
        assert snapshot('dot') == 'a/b a/b DOT\na/b A/B\n', 'find interpreted regular expressions'
        send('u')
        drain()
        replace('a/b', '%', command='1SkReplace')
        assert snapshot('percent') == '% % a.b\na/b A/B\n', 'range or Vi percent replacement was not literal'
        send(':call writefile([string(&gdefault), string(has("nvim") || !exists("+edcompatible") || &edcompatible), string(&ignorecase), string(&magic), string(has("nvim") || stridx(&cpoptions, "/") >= 0)], ' + quoted(home / 'options') + ')\r')
        until(lambda: (home / 'options').exists(), 'options snapshot')
        assert (home / 'options').read_text() == '1\n1\n1\n0\n1\n', 'user options changed'
        send(':qa!\r')
        print('PASS: ' + editor + ' real replacement prompts, literal special characters, '
              'case, gdefault, confirmation refusal/cancellation and single-step undo')
    finally:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        os.close(fd)
        os.waitpid(pid, 0)


def main():
    available = editors()
    if not available:
        print('SKIP: Vim/Neovim not available')
        return
    for editor in available:
        with tempfile.TemporaryDirectory(prefix='shell-kit-vim-actions-') as folder:
            home = Path(folder)
            env = fixture(home)
            headless(editor, home, env)
            interactive(editor, home, env)


if __name__ == '__main__':
    main()
