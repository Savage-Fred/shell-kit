#!/usr/bin/env python3
"""Session safety and navigation checks on private servers, never live tmux."""
import os
from pathlib import Path
import shlex
import shutil
import subprocess as sp
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
BASH = os.environ.get('SHELL_KIT_TEST_BASH', '/bin/bash')
TMUX = shutil.which('tmux')
assert TMUX, 'tmux is required'
TMUX = str(Path(TMUX).resolve())
SCRIPT = ROOT / 'vanilla/tmux-workspace'

with tempfile.TemporaryDirectory(prefix='shell-kit-tmux-') as tmp:
    home = Path(tmp)
    bindir = home / 'bin'
    bindir.mkdir()
    socket = str(home / 'tmux.sock')
    env = dict(os.environ, HOME=tmp, TERM='xterm-256color', HISTFILE='/dev/null',
               PATH=str(bindir) + os.pathsep + os.environ['PATH'],
               SHELL_KIT_ROOT=str(ROOT), SHELL_KIT_TMUX_SCOPE='off')
    for key in ('TMUX', 'TMUX_PANE', 'BASH_ENV', 'ENV', 'ZDOTDIR'):
        env.pop(key, None)
    # This shim keeps every script call on the test server even outside tmux.
    shim = bindir / 'tmux'
    shim.write_text('#!/bin/sh\nexec ' + shlex.quote(TMUX) + ' -S ' +
                    shlex.quote(socket) + ' "$@"\n')
    shim.chmod(0o755)

    def tm(*args, check=True):
        return sp.run([TMUX, '-S', socket, *args], env=env, text=True,
                      capture_output=True, check=check, timeout=10)

    def run(*args, check=True, extra=None):
        return sp.run([BASH, str(SCRIPT), *args], env=dict(env, **(extra or {})),
                      text=True, capture_output=True, check=check, timeout=10)

    def wait_for(predicate, description):
        until = time.monotonic() + 5
        while time.monotonic() < until:
            if predicate():
                return
            time.sleep(0.04)
        raise AssertionError('timeout: ' + description)

    def exists(target):
        return tm('has-session', '-t', target, check=False).returncode == 0

    def create(name, command=None):
        args = ['new-session', '-d', '-P', '-F', '#{session_id}|#{pane_id}', '-s', name]
        if command:
            args.append(command)
        return tm(*args).stdout.strip().split('|')

    clients = []
    try:
        assert 'No sessions' in run('status').stdout
        assert 'No sessions' in run().stdout
        tm('-f', '/dev/null', 'new-session', '-d', '-s', 'bootstrap', BASH + ' --noprofile --norc -i')
        tm('set-option', '-g', 'default-shell', BASH)
        tm('set-option', '-g', 'default-command', '')
        idle, idle_pane = create('idle')
        foreground, fg_pane = create('foreground')
        background, bg_pane = create('background')
        stopped, stopped_pane = create('stopped')
        attached, attached_pane = create('attached')
        direct, direct_pane = create('direct', 'exec sleep 300')
        builtin, builtin_pane = create('builtin', BASH + " --noprofile --norc -c 'read -r answer'")
        retained, retained_pane = create('retained')
        linked, linked_pane = create('linked')
        shared, shared_pane = create('shared')
        tm('link-window', '-s', linked + ':0', '-t', shared + ':1')
        tm('set-option', '-w', '-t', retained_pane, 'remain-on-exit', 'on')
        tm('send-keys', '-t', retained_pane, 'exit', 'Enter')
        tm('send-keys', '-t', fg_pane, 'sleep 300', 'Enter')
        tm('send-keys', '-t', bg_pane, 'sleep 300 &', 'Enter')
        tm('send-keys', '-t', stopped_pane, 'sleep 300', 'Enter')
        wait_for(lambda: tm('display-message', '-p', '-t', stopped_pane,
                            '#{pane_current_command}').stdout.strip() == 'sleep', 'foreground job')
        tm('send-keys', '-t', stopped_pane, 'C-z')
        client = sp.Popen([TMUX, '-S', socket, '-C', 'attach-session', '-t', attached],
                          env=env, stdin=sp.PIPE, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        clients.append(client)
        wait_for(lambda: tm('display-message', '-p', '-t', attached,
                            '#{session_attached}').stdout.strip() == '1', 'attached negative control')
        wait_for(lambda: tm('display-message', '-p', '-t', retained_pane,
                            '#{pane_dead}').stdout.strip() == '1', 'retained dead pane')
        report = run('status').stdout
        assert 'CPU ' in report and 'MiB' in report, report
        assert 'active/background job' in report, report
        assert 'sleep 300' not in report and '--noprofile' not in report, report
        assert 'idle shells' in report, report
        assert 'custom pane command' in report and 'linked window' in report, report
        assert 'REMOVE ' not in run('prune', '1').stdout, 'new sessions must survive'
        # Age every session equally without altering real timestamps or sleeping.
        date = bindir / 'date'
        date.write_text('#!/bin/sh\nprintf "%s\\n" ' + str(int(time.time()) + 3 * 86400) + '\n')
        date.chmod(0o755)
        preview = run('prune', '2').stdout
        assert 'REMOVE ' + idle + ' ' in preview, preview
        for protected in (foreground, background, stopped, attached, direct, builtin, retained, linked, shared):
            assert 'KEEP   ' + protected + ' ' in preview, (protected, preview)
        assert exists(idle), 'preview removed the candidate'
        applied = run('prune', '2', '--apply').stdout
        assert 'REMOVED ' + idle + ' ' in applied and not exists(idle), applied
        for protected in (foreground, background, stopped, attached, direct, builtin, retained, linked, shared):
            assert exists(protected), (protected, applied)

        # Navigation goes to the exact current pane, preserving cwd with spaces.
        workdir = home / 'working directory'
        workdir.mkdir()
        nav, nav_pane = create('navigation')
        tm('send-keys', '-t', nav_pane, 'cd ' + shlex.quote(str(workdir)), 'Enter')
        wait_for(lambda: tm('display-message', '-p', '-t', nav_pane,
                            '#{pane_current_path}').stdout.strip() == str(workdir), 'cwd')
        inside = dict(TMUX=socket + ',0,0', TMUX_PANE=nav_pane)
        run('split', extra=inside)
        assert len(tm('list-panes', '-t', nav).stdout.splitlines()) == 2
        wait_for(lambda: set(tm('list-panes', '-t', nav, '-F', '#{pane_current_path}').stdout.splitlines()) == {str(workdir)}, 'split pane cwd')
        run('pane', 'right', extra=inside)
        run('pane', extra=inside)
        run('window', extra=inside)
        assert len(tm('list-windows', '-t', nav).stdout.splitlines()) == 2
        run('zoom', extra=inside)
        assert tm('display-message', '-p', '-t', nav_pane, '#{window_zoomed_flag}').stdout.strip() == '1'
        run('next', extra=inside)
        run('prev', extra=inside)
        assert run('split', check=False).returncode != 0

        # A typo must not silently attach a longer prefix match.
        assert run('attach', 'navigatio', check=False).returncode != 0
        for bad in ('0', '-1', '01', '1x', '999999999999999999999'):
            assert run('prune', bad, '--apply', check=False).returncode != 0, bad
        assert run('prune', '2', '--force', check=False).returncode != 0
        assert run('new', 'bad:name', check=False).returncode != 0

        # A job starting between initial inventory and recheck must protect it.
        race, race_pane = create('raced')
        marker = home / 'ps-calls'
        real_ps = shutil.which('ps')
        ps_shim = bindir / 'ps'
        ps_shim.write_text('#!/bin/sh\n' +
                          'n=0; [ ! -f ' + shlex.quote(str(marker)) + ' ] || n=$(cat ' + shlex.quote(str(marker)) + ')\n' +
                          'n=$((n+1)); printf "%s\\n" "$n" > ' + shlex.quote(str(marker)) + '\n' +
                          'if [ "$n" -eq 2 ]; then\n' +
                          shlex.quote(TMUX) + ' -S ' + shlex.quote(socket) + ' send-keys -t ' + shlex.quote(race_pane) + " 'sleep 300 &' Enter\n" +
                          'sleep 0.1\nfi\nexec ' + shlex.quote(real_ps) + ' "$@"\n')
        ps_shim.chmod(0o755)
        # Keep navigation protected, leaving the race fixture as sole candidate.
        tm('send-keys', '-t', nav_pane, 'sleep 300 &', 'Enter')
        time.sleep(0.1)
        changed = run('prune', '2', '--apply').stdout
        assert exists(race) and 'changed during recheck' in changed, changed
        # A new window arriving after process recheck must fail the in-server
        # topology guard even if session_activity did not change.
        topology, topology_pane = create('topology')
        # A transient S state during login startup is not proof of a prompt.
        # First observe a prompt from a command that ran after startup, with
        # prompt hooks disabled; then require three consecutive idle snapshots.
        ready_prompt = 'SHELL_KIT_TOPOLOGY_READY> '
        tm('send-keys', '-t', topology_pane,
           'unset PROMPT_COMMAND; PS1=' + shlex.quote(ready_prompt), 'Enter')
        wait_for(lambda: tm('capture-pane', '-p', '-t', topology_pane).stdout.rstrip().endswith(ready_prompt.rstrip()),
                 'topology shell reaches controlled prompt')
        idle_observations = [0]

        def topology_ready():
            metrics = run('status').stdout.split('  topology\n', 1)[1].splitlines()[0]
            idle_observations[0] = idle_observations[0] + 1 if 'idle shells' in metrics else 0
            return idle_observations[0] >= 3

        wait_for(topology_ready, 'topology shell stays idle before race injection')
        shim.write_text('#!/bin/sh\nfor arg in "$@"; do\n' +
                        'if [ "$arg" = if-shell ]; then\n' +
                        shlex.quote(TMUX) + ' -S ' + shlex.quote(socket) +
                        ' new-window -d -t ' + shlex.quote(topology + ':') +
                        " 'exec sleep 300'\nfi\ndone\nexec " +
                        shlex.quote(TMUX) + ' -S ' + shlex.quote(socket) + ' "$@"\n')
        topology_result = run('prune', '2', '--apply').stdout
        assert exists(topology) and 'changed before removal' in topology_result, topology_result
        assert len(tm('list-windows', '-t', topology).stdout.splitlines()) == 2
        ps_shim.write_text('#!/bin/sh\nexit 1\n')
        failed = run('prune', '2', '--apply', check=False)
        assert failed.returncode != 0 and exists(race), failed.stdout
        print('PASS: session preview/apply, attached/jobs/stopped/linked/dead controls,')
        print('      snapshot failure/job and topology races, exact names, mobile navigation, socket isolation')
        print(sp.run([BASH, '--version'], text=True, capture_output=True).stdout.splitlines()[0])
        print(tm('-V').stdout.strip())
    finally:
        for client in clients:
            client.terminate()
            client.wait(timeout=5)
        tm('kill-server', check=False)
        time.sleep(0.1)  # Let shells finish HUP cleanup before deleting HOME.

# The installer links runtime/bin/tmux-workspace to the checkout, and t/tn call
# it by that name: delegated commands and new servers must still find tsessions
# and its systemd scope. Stubs record the scope without touching systemd.
with tempfile.TemporaryDirectory(prefix='shell-kit-tmux-link-') as tmp:
    home = Path(tmp)
    bindir = home / 'bin'
    bindir.mkdir()
    socket = str(home / 'tmux.sock')
    log = home / 'scope.log'
    stubs = {'tmux': 'exec ' + shlex.quote(TMUX) + ' -S ' + shlex.quote(socket) + ' "$@"',
             'systemctl': 'exit 0',
             'systemd-run': 'echo scoped >> ' + shlex.quote(str(log)) +
                            '\nwhile [ "$1" != tmux ]; do shift; done\nexec "$@"'}
    for name, body in stubs.items():
        (bindir / name).write_text('#!/bin/sh\n' + body + '\n')
        (bindir / name).chmod(0o755)
    link = bindir / 'tmux-workspace'
    link.symlink_to(SCRIPT)
    env = dict(os.environ, HOME=tmp, TERM='xterm-256color', SHELL_KIT_TMUX_SCOPE='test-scope',
               PATH=str(bindir) + os.pathsep + os.environ['PATH'])
    for key in ('TMUX', 'TMUX_PANE', 'SHELL_KIT_ROOT', 'BASH_ENV', 'ENV'):
        env.pop(key, None)
    try:
        # Attaching needs a terminal; the session is created before that.
        sp.run([BASH, str(link), 'new', 'linked'], env=env, capture_output=True, timeout=10)
        assert log.exists() and log.read_text() == 'scoped\n', 'new server skipped the tsessions scope'
        found = sp.run([BASH, str(link), 'find', 'linked'], env=env, text=True,
                       capture_output=True, timeout=10)
        assert found.returncode == 0 and 'linked' in found.stdout, found.stderr
        print('PASS: installed symlink reaches tsessions for find and scoped session creation')
    finally:
        sp.run([TMUX, '-S', socket, 'kill-server'], capture_output=True)
