#!/usr/bin/env python3
"""Real phone-sized vanilla help: F-key toggle, q, resize, and target ownership."""
import fcntl
import os
from pathlib import Path
import pty
import select
import shlex
import shutil
import signal
import struct
import subprocess as sp
import tempfile
import termios
import time

ROOT = Path(__file__).resolve().parents[1]
BASH = os.environ.get('SHELL_KIT_TEST_BASH', '/bin/bash')
TMUX = shutil.which('tmux')
assert TMUX and shutil.which('less'), 'tmux and less are required'
TMUX = str(Path(TMUX).resolve())

with tempfile.TemporaryDirectory(prefix='shell-kit-reference-mobile-') as tmp:
    home = Path(tmp)
    root_link = home / '.local/share/shell-kit'
    runtime = home / '.local/share/shell-kit-runtime/bin'
    runtime.mkdir(parents=True)
    root_link.symlink_to(ROOT)
    (runtime / 'cheat').symlink_to(ROOT / 'vanilla/cheat')
    env = dict(os.environ, HOME=tmp, TERM='xterm-256color', CHEAT_CLIENT='phone',
               XDG_CONFIG_HOME=str(home / 'server config'), HISTFILE='/dev/null')
    for key in ('TMUX', 'TMUX_PANE', 'BASH_ENV', 'ENV', 'ZDOTDIR'):
        env.pop(key, None)
    socket = str(home / 'tmux.sock')
    pid, fd = pty.fork()
    if pid == 0:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack('HHHH', 20, 42, 0, 0))
        os.execve(TMUX, [TMUX, '-S', socket, '-f', str(ROOT / 'integrations/tmux.conf'),
                        'new-session', '-s', 'work',
                        shlex.join([BASH, '--noprofile', '--norc', '-i'])], env)

    def tm(*args, check=True):
        return sp.run([TMUX, '-S', socket, *args], env=env, text=True,
                      capture_output=True, check=check, timeout=10).stdout.strip()

    def rows():
        return [row.split('|') for row in tm(
            'list-panes', '-a', '-F',
            '#{pane_id}|#{window_id}|#{session_id}|#{@shell_kit}|#{@shell_kit_origin}',
            check=False).splitlines()]

    def helpers():
        return [row for row in rows() if row[3]]

    def wait_for(predicate, message):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            while select.select([fd], [], [], 0)[0]:
                try:
                    if not os.read(fd, 65536):
                        break
                except OSError:
                    break
            if predicate():
                return
            time.sleep(.03)
        raise AssertionError(message + ': ' + repr(rows()) + '\n' + tm(
            'list-panes', '-a', '-F', '#{pane_id}|#{pane_dead}|#{pane_current_command}|#{pane_active}|#{window_active}|#{remain-on-exit}', check=False)
            + '\n' + tm('list-clients', '-F', '#{client_name}|#{session_name}|#{pane_id}|#{client_key_table}', check=False)
            + '\n' + tm('capture-pane', '-p', '-t', work, check=False)
            + '\n' + (tm('capture-pane', '-p', '-t', helpers()[0][0], check=False) if helpers() else '')
            + '\n' + tm('list-panes', '-a', '-F', '#{pane_id}|#{pane_width}|#{pane_height}', check=False))

    def guide_ready():
        return bool(helpers()) and 'q/F1-F6 close' in tm(
            'capture-pane', '-p', '-t', helpers()[0][0], check=False)

    try:
        wait_for(lambda: bool(rows()), 'work shell did not start')
        work, window, session, _, _ = rows()[0]
        tm('set-option', '-g', 'remain-on-exit', 'on')
        wait_for(lambda: 'bash-' in tm('capture-pane', '-p', '-t', work), 'shell prompt')
        os.write(fd, b'\x1bOQ')
        wait_for(guide_ready, 'F2 did not open mobile help')
        assert len(helpers()) == 1 and helpers()[0][4] == window, helpers()
        assert helpers()[0][1] != window, 'phone help must occupy its own window'
        assert len(rows()) == 2, rows()
        os.write(fd, b'\x1bOQ')
        wait_for(lambda: not helpers(), 'second F2 did not close help')
        assert rows()[0][0] == work and len(rows()) == 1, rows()

        # A plain command also toggles; explicit target beats a different
        # TMUX_PANE and the caller's config beats the server startup config.
        other = tm('new-session', '-d', '-P', '-F', '#{pane_id}', '-s', 'other',
                   shlex.join([BASH, '--noprofile', '--norc', '-i']))
        config = home / 'caller config'
        personal = config / 'shell-kit/sheets'
        personal.mkdir(parents=True)
        (personal / 'vim.md').write_text('# Caller private Vim\n\nPRIVATE-CALLER-GUIDE\n')
        caller = dict(env, TMUX=socket + ',0,0', TMUX_PANE=other,
                      XDG_CONFIG_HOME=str(config))

        def cheat(*args):
            sp.run([BASH, str(ROOT / 'vanilla/cheat'), *args], env=caller,
                   text=True, capture_output=True, check=True, timeout=10)

        cheat('vim', work)
        wait_for(guide_ready, 'direct command did not open help')
        assert helpers()[0][2] == session and helpers()[0][4] == window, helpers()
        capture = tm('capture-pane', '-p', '-t', helpers()[0][0])
        assert 'PRIVATE-CALLER-GUIDE' in capture, capture
        cheat('vim', work)
        wait_for(lambda: not helpers(), 'repeated command did not toggle help')
        assert len(rows()) == 2 and any(row[0] == work for row in rows()), rows()

        cheat('open', 'vim', work)
        wait_for(guide_ready, 'explicit open did not open help')
        cheat('open', 'vim', work)
        assert len(helpers()) == 1, 'open duplicated an existing guide'
        os.write(fd, b'q')
        wait_for(lambda: not helpers(), 'q retained a dead help pane')
        assert len(rows()) == 2 and any(row[0] == work for row in rows()), rows()

        cheat('vim', work)
        wait_for(guide_ready, 'guide did not reopen for resize')
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 32, 78, 0, 0))
        os.kill(pid, signal.SIGWINCH)
        wait_for(lambda: tm('display-message', '-p', '-t', helpers()[0][0],
                            '#{window_width}') == '78', 'help did not follow resize')
        os.write(fd, b'\x1bOQ')
        wait_for(lambda: not helpers(), 'F2 did not close resized help')
        assert len(rows()) == 2 and any(row[0] == work for row in rows()), rows()
        print('PASS: mobile F2/command toggles, q cleanup, resize, target/XDG ownership')
    finally:
        tm('kill-server', check=False)
        os.close(fd)
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        os.waitpid(pid, 0)
